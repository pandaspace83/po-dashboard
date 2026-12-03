"""Classification: what a question asks for, in up to three parts (DEC-66, ARCHITECTURE §17.2).

Rules first. Identifier patterns and plain words decide most questions; a word asking for a change makes its part
UNSUPPORTED. The model (temperature 0, `prompts/intent_classification.md`) is asked only for a sentence the rules cannot
decide. Whatever it sends back is checked by code: every identifier must be in the person's words or in the records an
earlier answer cited, otherwise it is dropped and the part becomes CLARIFY (never invent). The confidence is worked out
here from those checks, never taken from the model. Whether a record exists is found by the read step, not here.
"""

from __future__ import annotations

import calendar
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Literal

from pydantic import ValidationError

from po_dashboard.assistant import prompting, replies
from po_dashboard.assistant.backend import Names
from po_dashboard.assistant.contracts import (
    MAX_PARTS,
    Classification,
    Confidence,
    Identifiers,
    Intent,
    ModelCall,
    ModelClassification,
    ModelPart,
    Part,
    Reason,
    Side,
    SourceRef,
    Step,
)
from po_dashboard.config import Settings
from po_dashboard.customers.keys import name_key, po_key
from po_dashboard.models import llm

PROMPT_VERSION, SYSTEM = prompting.load("intent_classification")
PROMPT_NAME = f"intent_classification v{PROMPT_VERSION}"
SCHEMA = prompting.flat_schema(ModelClassification.model_json_schema())

# What asks the model: the gateway's call, replaced by a stub in tests.
Chat = Callable[..., llm.Extraction]

COULD_NOT_TELL = "Could you say that another way?"  # when the model's reply cannot be used
# A question back from the model is shown only when it reads as words: never a placeholder such as
# "@missing_po_number" or a field name (DEF-038). Otherwise COULD_NOT_TELL is asked instead.
_PLAIN_WORDS = re.compile(r"[A-Za-z][A-Za-z0-9 ,.'\u2019?!:;()/#&-]*")


def _readable(text: str) -> bool:
    return bool(_PLAIN_WORDS.fullmatch(text)) and len(text.split()) >= 3 and "_" not in text
WHICH_RECORD = "Which PO, vendor or customer is the message about?"  # a draft that names nothing
WHAT_FOR = "What would you like to know? Ask about a PO, a vendor or a customer, or ask for a draft."  # only chat

# ---------------------------------------------------------------------------------------------------------------------
# The rules

_LEAD = (
    r"(?:please|kindly|now|then|also|just|go ahead and|can you|could you|would you|will you|i want to|i need to|"
    r"i would like to|i'd like to|i want you to|you should|you must|let's|lets)"
)
_CHANGE = (
    r"delete|remove|update|approve|accept|reject|close|cancel|send|pay|mark|edit|change|reopen|re-open|merge|"
    r"import|upload|create|add|resend"
)
# A change verb in command position: at the start, after a joining word, or after "please", "can you" and the like.
# "update me", "send me a list" and "any update" are not changes.
CHANGE_WORDS = re.compile(
    rf"(?:^|[,;:]|\band\b|\bthen\b)\s*(?:{_LEAD}\s+)*(?:{_CHANGE})\b(?!\s+(?:me|us|on)\b)",
    re.IGNORECASE,
)
# What stays admin-only on the screens stays admin-only here (OPEN-30). The rules decide it, so the refusal never
# waits for the model or fails when the model is stopped (PD-9.12).
ADMIN_ONLY = re.compile(
    r"\b(?:audit\s+(?:trail|log)|people\s+list|user\s+list|(?:all|the|list of)\s+(?:users|people)|mailbox(?:es)?|"
    r"passwords?|who\s+(?:has\s+)?(?:signed|logged)\s+in)\b",
    re.I,
)
DRAFT_WORDS = re.compile(
    r"\b(?:draft|compose|write|(?:a|an|the)\s+(?:note|email|e-mail|message|reply|follow-up|follow up)\s+(?:to|for))\b",
    re.IGNORECASE,
)
SUMMARY_WORDS = re.compile(
    r"\b(?:summar(?:y|ise|ize|ies)|overview|list|everything|all\s+(?:the\s+)?(?:open|late|pos?|orders|invoices|"
    r"exceptions|items|lines)|open items|exceptions|needs? attention|(?:vendor|supplier)s?'?\s+performance|"
    r"scorecards?)\b",
    re.IGNORECASE,
)
QUESTION_WORDS = re.compile(
    r"\b(?:why|what|when|where|which|who|how\s+(?:many|much|long|late)|status|is|are|was|were|has|have|did|does|"
    r"do|can)\b|\?",
    re.IGNORECASE,
)

_CUSTOMER_PO = re.compile(r"\b(?:customer\s+po|cust\s+po)\s*(?:number|no\.?|#)?\s*[:#]?\s*([A-Za-z0-9]*\d[\w-]*)", re.I)
_CP = re.compile(r"\bCP[-\s]?\d+[\w-]*", re.I)
_PO = re.compile(r"\bPO[\s#:-]*\d[\w-]*", re.I)
_INVOICE = re.compile(r"\b(?:invoice|inv)\s*(?:number|no\.?|#)?\s*[:#-]?\s*(\d{3,}[\w-]*)", re.I)
_ISO = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_US = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_CUSTOMER_SIDE = re.compile(r"\b(?:customer|customers|sales invoice|quickbooks|reconcil\w*)\b", re.I)
_PURCHASING_SIDE = re.compile(r"\b(?:vendor|vendors|supplier|suppliers|purchase order|acknowledg\w*|shipment)\b", re.I)
_SENTENCES = re.compile(r"(?<=[?!;])\s+|(?<=\.)\s+(?=[A-Z])|\n+")


def sentences(question: str) -> list[str]:
    return [s.strip() for s in _SENTENCES.split(question) if s.strip()]


def _names_found(words: str, names: Names) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The vendor and customer names on record that stand whole in the words, compared as `name_key` compares them
    (case and runs of spaces ignored), in the order the words give them, each as the record writes it. Where two
    overlap ("Acme" inside "Acme Fasteners"), the longer wins, across vendors and customers alike; a name that is both a
    vendor and a customer is both. Never a near match (DEC-66, DEC-77 (1))."""
    text = name_key(words)
    wanted = [(name, 0) for name in names.vendors] + [(name, 1) for name in names.customers]
    taken: list[tuple[int, int, str, int]] = []
    for name, kind in sorted(dict.fromkeys(wanted), key=lambda pair: -len(name_key(pair[0]))):
        key = name_key(name)
        if not key:
            continue
        for m in re.finditer(r"(?<!\w)" + re.escape(key) + r"(?!\w)", text):
            span = (m.start(), m.end())
            clash = [t for t in taken if span[0] < t[1] and t[0] < span[1]]
            if all((t[0], t[1]) == span and name_key(t[2]) == key for t in clash):
                taken.append((*span, name, kind))
    taken.sort()
    vendors = tuple(dict.fromkeys(name for _, _, name, kind in taken if kind == 0))
    customers = tuple(dict.fromkeys(name for _, _, name, kind in taken if kind == 1))
    return vendors, customers


def names_in(words: str, names: tuple[str, ...]) -> tuple[str, ...]:
    """The names of one list that stand whole in the words (see `_names_found`)."""
    return _names_found(words, Names(vendors=names))[0]


def find_identifiers(words: str, names: Names | None = None) -> Identifiers:
    """The identifiers and dates the words state, found by pattern, as written, and the vendor and customer names on
    record that stand whole in them (`_names_found`). A name not on record is read only by the model, and code checks
    it."""
    vendors, customers = _names_found(words, names) if names else ((), ())
    customer_pos = [m.group(1) for m in _CUSTOMER_PO.finditer(words)]
    left = _CUSTOMER_PO.sub(" ", words)
    customer_pos += [m.group(0) for m in _CP.finditer(left) if m.group(0) not in customer_pos]
    left = _CP.sub(" ", left)
    pos = [m.group(0) for m in _PO.finditer(left)]
    invoices = [m.group(1) for m in _INVOICE.finditer(words)]
    dates: list[date] = []
    for m in _ISO.finditer(words):
        dates += _valid(m.group(0))
    for m in _US.finditer(words):
        dates += _valid(f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}")
    side: Side | None = None
    customer_side = bool(customer_pos or invoices or customers or _CUSTOMER_SIDE.search(words))
    purchasing_side = bool(pos or vendors or _PURCHASING_SIDE.search(words))
    if customer_side != purchasing_side:
        side = Side.CUSTOMER if customer_side else Side.PURCHASING
    return Identifiers(
        po_numbers=tuple(dict.fromkeys(pos)),
        customer_po_numbers=tuple(dict.fromkeys(customer_pos)),
        invoice_numbers=tuple(dict.fromkeys(invoices)),
        vendors=vendors,
        customers=customers,
        dates=tuple(dict.fromkeys(dates)),
        side=side,
    )


def _valid(text: str) -> list[date]:
    try:
        return [date.fromisoformat(text)]
    except ValueError:
        return []


@dataclass(frozen=True)
class _Ruled:
    """What the rules made of one sentence: a decision, or none and a hint."""

    part: Part | None
    hint: Intent | None = None  # when the rules cannot decide but lean one way


def _rule(words: str, names: Names | None = None) -> _Ruled:
    ids = find_identifiers(words, names)
    if CHANGE_WORDS.search(words):
        return _Ruled(Part(intent=Intent.UNSUPPORTED, words=words, identifiers=ids,
                           reasons=(Reason.CHANGE_WORDS,), confidence=Confidence.HIGH))  # fmt: skip
    if ADMIN_ONLY.search(words):
        return _Ruled(Part(intent=Intent.UNSUPPORTED, words=words, identifiers=ids,
                           reasons=(Reason.ADMIN_ONLY,), confidence=Confidence.HIGH))  # fmt: skip
    draft, summary, question = (bool(r.search(words)) for r in (DRAFT_WORDS, SUMMARY_WORDS, QUESTION_WORDS))
    named = not ids.empty
    names_a_record = bool(ids.named)
    if draft and summary:
        return _Ruled(None)
    if draft:
        if names_a_record:
            reasons: tuple[Reason, ...] = (Reason.DRAFT_WORDS, Reason.IDENTIFIER)
            return _Ruled(Part(intent=Intent.DRAFT, words=words, identifiers=ids, reasons=reasons,
                               confidence=Confidence.HIGH))  # fmt: skip
        return _Ruled(None, hint=Intent.DRAFT)
    if summary:
        reasons = (Reason.SUMMARY_WORDS, Reason.IDENTIFIER) if named else (Reason.SUMMARY_WORDS,)
        return _Ruled(Part(intent=Intent.SUMMARIZE, words=words, identifiers=ids, reasons=reasons,
                           confidence=Confidence.HIGH if named else Confidence.MEDIUM))  # fmt: skip
    if named:
        reasons = (Reason.IDENTIFIER, Reason.QUESTION_WORDS) if question else (Reason.IDENTIFIER,)
        return _Ruled(Part(intent=Intent.ASK, words=words, identifiers=ids, reasons=reasons,
                           confidence=Confidence.HIGH if question else Confidence.MEDIUM))  # fmt: skip
    return _Ruled(None)


# ---------------------------------------------------------------------------------------------------------------------
# The identifier check: nothing the model names is kept unless the person's words, or an earlier answer, hold it


def _loose(identifier: str) -> re.Pattern[str]:
    chunks = [re.escape(c) for c in re.split(r"[\s#:\-]+", identifier.strip()) if c]
    return re.compile(r"(?<![A-Za-z0-9])" + r"[\s#:\-]*".join(chunks) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def in_words(identifier: str, words: str) -> bool:
    return bool(identifier.strip()) and bool(_loose(identifier).search(words))


def _in_context(identifier: str, context: tuple[SourceRef, ...]) -> bool:
    for source in context:
        if po_key(identifier) == po_key(source.key) or name_key(identifier) == name_key(source.key):
            return True
        if source.customer and name_key(identifier) == name_key(source.customer):
            return True
    return False


def date_in(day: date, words: str) -> bool:
    iso, month, d = day.isoformat(), day.month, day.day
    if iso in words:
        return True
    if re.search(rf"(?<!\d)0?{month}/0?{d}(?:/(?:{day.year}|{day.year % 100:02d}))?(?!\d)", words):
        return True
    names = f"{calendar.month_name[month]}|{calendar.month_abbr[month]}"
    return bool(
        re.search(rf"\b(?:{names})\.?\s+0?{d}(?:st|nd|rd|th)?\b", words, re.I)
        or re.search(rf"\b0?{d}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{names})\b", words, re.I)
    )


_WHICH = {
    "po_numbers": "Which PO do you mean?",
    "customer_po_numbers": "Which customer PO do you mean?",
    "invoice_numbers": "Which invoice do you mean?",
    "vendors": "Which vendor do you mean?",
    "customers": "Which customer do you mean?",
    "dates": "Which date do you mean?",
}


# The questions that wait for a PO number (PD-9.15): the answer to one of these is asked again with the number.
WHICH_PO = (_WHICH["po_numbers"], _WHICH["customer_po_numbers"])


def _checked(ids: Identifiers, words: str, context: tuple[SourceRef, ...]) -> tuple[Identifiers, list[str]]:
    """The identifiers that are in the words or the verified context, and a question for each kind that lost one."""
    kept: dict[str, tuple[str, ...]] = {}
    lost: list[str] = []
    for field in ("po_numbers", "customer_po_numbers", "invoice_numbers", "vendors", "customers"):
        values: tuple[str, ...] = getattr(ids, field)
        good = tuple(v for v in values if in_words(v, words) or _in_context(v, context))
        kept[field] = good
        if len(good) < len(values):
            lost.append(_WHICH[field])
    dates = tuple(d for d in ids.dates if date_in(d, words))
    if len(dates) < len(ids.dates):
        lost.append(_WHICH["dates"])
    return Identifiers(**kept, dates=dates, side=ids.side), lost


# ---------------------------------------------------------------------------------------------------------------------
# The model step


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def _from_model(
    sentence: str, reply: ModelClassification, hint: Intent | None, context: tuple[SourceRef, ...],
    names: Names | None = None,
) -> list[Part]:  # fmt: skip
    one_part = len(reply.parts) == 1
    parts: list[Part] = []
    for given in reply.parts:
        # The words are the person's own: a part whose words are not in the sentence is not kept as the model wrote it.
        in_sentence = _norm(given.words) in _norm(sentence)
        words = given.words if in_sentence else sentence
        if not in_sentence and not one_part:
            raise ValueError("a part's words are not in the question")
        parts.append(_checked_part(given, words, hint if one_part else None, context, names))
    return parts


def _checked_part(
    given: ModelPart, words: str, hint: Intent | None, context: tuple[SourceRef, ...], names: Names | None = None
) -> Part:
    ids, lost = _checked(given.identifiers, words, context)
    # What the patterns and the names on record see, so a number or a name the model left out is still used.
    found = find_identifiers(words, names)
    ids = Identifiers(
        po_numbers=ids.po_numbers or found.po_numbers,
        customer_po_numbers=ids.customer_po_numbers or found.customer_po_numbers,
        invoice_numbers=ids.invoice_numbers or found.invoice_numbers,
        vendors=ids.vendors or found.vendors,
        customers=ids.customers or found.customers,
        dates=ids.dates or found.dates,
        side=ids.side or found.side,
    )
    reasons = [Reason.MODEL]
    intent = given.intent
    if CHANGE_WORDS.search(words):
        intent = Intent.UNSUPPORTED  # the safe way when the model and the rules differ about a change
        reasons.append(Reason.CHANGE_WORDS)
    elif intent is Intent.UNSUPPORTED:
        reasons.append(Reason.OUTSIDE_RECORDS)
    missing = tuple(m for s in given.missing if _readable(m := s.strip()[:200]))  # never a raw code (DEF-038)
    confidence = Confidence.HIGH if hint is not None and hint is intent else Confidence.MEDIUM
    if hint is not None and hint is not intent:
        reasons.append(Reason.RULES_AND_MODEL_DIFFER)
        confidence = Confidence.LOW
    if lost and intent is not Intent.UNSUPPORTED:
        # Never invent: the identifier the model named is not in the words, so the person is asked.
        intent, missing, confidence = Intent.CLARIFY, tuple(dict.fromkeys(lost)), Confidence.LOW
        reasons.append(Reason.IDENTIFIER_DROPPED)
    elif intent is Intent.DRAFT and not ids.named:
        intent, missing, confidence = Intent.CLARIFY, (WHICH_RECORD,), Confidence.LOW
        reasons.append(Reason.NO_RECORD_NAMED)
    elif intent is Intent.CLARIFY and not missing:
        missing = (COULD_NOT_TELL,)
    if intent is not Intent.CLARIFY:
        missing = ()
    return Part(
        intent=intent, words=words, identifiers=ids, missing=missing, reasons=tuple(reasons), confidence=confidence
    )


def _ask_model(sentence: str, hint: Intent | None, context: tuple[SourceRef, ...], settings: Settings,
               chat: Chat, names: Names | None = None) -> tuple[list[Part], ModelCall]:  # fmt: skip
    try:
        got = chat(settings, system=SYSTEM, user=prompting.fence(sentence), json_schema=SCHEMA, max_reply_tokens=400)
    except llm.BadAnswer:
        return [_could_not_tell(sentence)], ModelCall(step=Step.CLASSIFY, prompt_version=PROMPT_NAME, seconds=0,
                                                      outcome="bad_answer")  # fmt: skip
    try:
        outcome: Literal["ok", "bad_answer"] = "ok"
        parts = _from_model(sentence, ModelClassification.model_validate(got.answer), hint, context, names)
    except (ValidationError, ValueError):
        parts, outcome = [_could_not_tell(sentence)], "bad_answer"
    call = ModelCall(step=Step.CLASSIFY, prompt_version=PROMPT_NAME, seconds=got.seconds,
                     prompt_tokens=got.prompt_tokens, reply_tokens=got.reply_tokens, outcome=outcome)  # fmt: skip
    return parts, call


def _could_not_tell(sentence: str) -> Part:
    return Part(intent=Intent.CLARIFY, words=sentence, missing=(COULD_NOT_TELL,), reasons=(Reason.MODEL,),
                confidence=Confidence.LOW)  # fmt: skip


# ---------------------------------------------------------------------------------------------------------------------


def classify(
    question: str,
    *,
    context: tuple[SourceRef, ...] = (),
    settings: Settings | None = None,
    chat: Chat = llm.chat_json,
    names: Names | None = None,
) -> tuple[Classification, tuple[ModelCall, ...]]:
    """The question's parts in the person's order, and the model calls made (none when the rules decided every
    sentence). `names` are the vendor and customer names on record, which code finds in the words. More than 3 parts
    is `too_many_parts`. `llm.ModelBusy` and `llm.ModelUnavailable` are not caught: the graph answers those."""
    settings = settings or Settings()
    # Catalog sentences (everyday chat, PD-9.15) beside a real question are dropped, so they add no part and no
    # question back (DEC-66). A message of nothing else never gets here from the graph, which answers it first; called
    # alone it is asked what it needs.
    found = [s for s in sentences(question) if not replies.is_catalog(s)]
    if not found and question.strip():
        only_chat = Part(intent=Intent.CLARIFY, words=question.strip(), missing=(WHAT_FOR,),
                         reasons=(Reason.CATALOG,), confidence=Confidence.HIGH)  # fmt: skip
        return Classification(parts=(only_chat,)), ()
    if len(found) > MAX_PARTS:
        return Classification(parts=(), too_many_parts=True), ()
    parts: list[Part] = []
    calls: list[ModelCall] = []
    for sentence in found:
        ruled = _rule(sentence, names)
        if ruled.part is not None:
            parts.append(ruled.part)
            continue
        made, call = _ask_model(sentence, ruled.hint, context, settings, chat, names)
        parts += made
        calls.append(call)
    if len(parts) > MAX_PARTS:
        return Classification(parts=(), too_many_parts=True), tuple(calls)
    return Classification(parts=tuple(parts)), tuple(calls)
