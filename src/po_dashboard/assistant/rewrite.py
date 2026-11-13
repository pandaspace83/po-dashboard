"""Rewriting a question that leans on the conversation (DEC-67, ARCHITECTURE §17.2).

Only when the question refers back ("it", "its", "that PO", "the same vendor", "what about") and an earlier answer's
sources hold a record it can mean. Verified context is the records an earlier answer cited, never the words of earlier
questions or answers. One record of the right kind: code puts it in, no model. Two or more: the person is asked which.
The model rewrites only when code cannot place the reference, and its rewrite is kept only if it passes every check;
otherwise the question stays as written. History never counts as evidence: the records are read again for every answer.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Literal

from pydantic import ValidationError

from po_dashboard.assistant import prompting
from po_dashboard.assistant.classify import CHANGE_WORDS, date_in, find_identifiers, in_words
from po_dashboard.assistant.contracts import (
    ModelCall,
    ModelRewrite,
    Rewrite,
    RewriteHow,
    SourceKind,
    SourceRef,
    Step,
    Turn,
)
from po_dashboard.config import Settings
from po_dashboard.models import llm

PROMPT_VERSION, SYSTEM = prompting.load("query_rewriting")
PROMPT_NAME = f"query_rewriting v{PROMPT_VERSION}"
SCHEMA = prompting.flat_schema(ModelRewrite.model_json_schema())

Chat = Callable[..., llm.Extraction]

K = SourceKind
_RECORDS = (K.PO, K.CUSTOMER_PO, K.SALES_INVOICE)  # what a bare "it" can mean
_NOUNS: dict[str, tuple[SourceKind, ...]] = {
    "po": (K.PO,),
    "purchase order": (K.PO,),
    "order": (K.PO, K.CUSTOMER_PO),
    "customer po": (K.CUSTOMER_PO,),
    "invoice": (K.SALES_INVOICE,),
    "vendor": (K.VENDOR,),
    "supplier": (K.VENDOR,),
    "customer": (K.CUSTOMER,),
}

_NOUN_PHRASE = re.compile(
    r"\b(?:that|this|the same|same)\s+(customer po|purchase order|po|order|invoice|vendor|supplier|customer)\b", re.I
)
_ITS = re.compile(r"\bits\b", re.I)
_IT = re.compile(r"\bit\b", re.I)
# A leaning word code cannot place: the model may be asked about these.
_LEANS = re.compile(
    r"\b(?:(?:what|how) about|the other (?:one|ones|po|pos|order|orders|invoice|invoices)|those|them|that one|"
    r"the same|same|and the|also)\b",
    re.I,
)
# The question's own filters: the Open items page's choices and the exception levels. A rewrite must keep each one.
_FILTERS = re.compile(
    r"\b(?:late|overdue|open|closed|unbilled|slipped|attention|confirmed|preliminary|shipped|acknowledged|"
    r"cancelled|partial(?:ly)?|no ack\w*|needs? update)\b",
    re.I,
)
_NUMBER = re.compile(r"\d[\d,.]*")


def refers_back(question: str) -> bool:
    """Whether the question leans on something earlier: a pronoun, "that PO", "the same vendor", "what about"."""
    return bool(_NOUN_PHRASE.search(question) or _IT.search(question) or _ITS.search(question)
                or _LEANS.search(question))  # fmt: skip


def _record_key(source: SourceRef) -> SourceRef:
    """A PO line stands for its PO."""
    if source.kind is K.PO_LINE:
        return SourceRef(kind=K.PO, key=source.key)
    return source


def _candidates(context: tuple[SourceRef, ...], kinds: tuple[SourceKind, ...]) -> tuple[SourceRef, ...]:
    found = (_record_key(s) for s in context)
    # An upload's period and a document are never what "it" means; a customer PO is told apart by its customer.
    return tuple(dict.fromkeys(s for s in found if s.kind in kinds))


def _text(source: SourceRef) -> str:
    match source.kind:
        case SourceKind.CUSTOMER_PO:
            return f"customer PO {source.key}"
        case SourceKind.SALES_INVOICE:
            return f"invoice {source.key}"
        case _:
            return source.key


# ---------------------------------------------------------------------------------------------------------------------
# Code: put the one record that fits in place of the reference


def _put(pattern: re.Pattern[str], text: str, into: str) -> str:
    return pattern.sub(lambda _match: text, into)


def _by_code(question: str, context: tuple[SourceRef, ...]) -> Rewrite | None:
    """A rewrite when code can place every reference (or must ask which), else None. A reference no record fits leaves
    the question as it was written."""
    refs: list[tuple[re.Pattern[str], tuple[SourceKind, ...], bool]] = []  # pattern, kinds, possessive
    for m in _NOUN_PHRASE.finditer(question):
        refs.append((re.compile(re.escape(m.group(0)), re.I), _NOUNS[m.group(1).lower()], False))
    if not find_identifiers(question).named:  # a question that names its own record needs no "it"
        if _ITS.search(question):
            refs.append((_ITS, _RECORDS, True))
        if _IT.search(question):
            refs.append((_IT, _RECORDS, False))
    if not refs:
        return None
    chosen: list[tuple[re.Pattern[str], SourceRef, bool]] = []
    for pattern, kinds, possessive in refs:
        found = _candidates(context, kinds)
        if len(found) >= 2:
            return Rewrite(original=question, question=question, how=RewriteHow.CLARIFY, candidates=found)
        if not found:
            return Rewrite(original=question, question=question, how=RewriteHow.UNCHANGED)
        chosen.append((pattern, found[0], possessive))
    out = question
    for pattern, record, possessive in chosen:
        text = _text(record) + ("'s" if possessive else "")
        out = _put(pattern, text, out)
    return Rewrite(original=question, question=out, how=RewriteHow.SUBSTITUTED)


# ---------------------------------------------------------------------------------------------------------------------
# The model, and what its rewrite must still be


def _context_words(context: tuple[SourceRef, ...]) -> str:
    return "\n".join(f"- {s.label}" for s in context)


def _known(source: SourceRef) -> str:
    period = f"{source.period[0].isoformat()} {source.period[1].isoformat()}" if source.period else ""
    return f"{source.key} {source.customer or ''} {period}"


def _keeps_everything(original: str, rewrite: str, context: tuple[SourceRef, ...]) -> bool:
    """The model's rewrite must hold what the question had, add only what the context holds, and ask for no change."""
    before, after = find_identifiers(original), find_identifiers(rewrite)
    for field in ("po_numbers", "customer_po_numbers", "invoice_numbers"):
        if not all(in_words(v, rewrite) for v in getattr(before, field)):
            return False
    if not all(date_in(d, rewrite) for d in before.dates):
        return False
    if not all(f.lower() in rewrite.lower() for f in _FILTERS.findall(original)):
        return False
    if before.side is not None and after.side is not None and before.side is not after.side:
        return False
    known = original + "\n" + "\n".join(_known(s) for s in context)
    for field in ("po_numbers", "customer_po_numbers", "invoice_numbers"):
        if not all(in_words(v, known) for v in getattr(after, field)):
            return False
    if not all(date_in(d, known) for d in after.dates):
        return False
    digits = {n.strip(",.") for n in _NUMBER.findall(known)}
    if not all(n.strip(",.") in digits for n in _NUMBER.findall(rewrite)):
        return False  # a number, quantity or date the question and the records do not hold
    return not (CHANGE_WORDS.search(rewrite) and not CHANGE_WORDS.search(original))


def _by_model(question: str, context: tuple[SourceRef, ...], settings: Settings,
              chat: Chat) -> tuple[Rewrite, ModelCall]:  # fmt: skip
    user = prompting.fence(question) + "\n\n" + prompting.fence(_context_words(context), "RECORDS")
    kept = Rewrite(original=question, question=question, how=RewriteHow.KEPT)
    try:
        got = chat(settings, system=SYSTEM, user=user, json_schema=SCHEMA, max_reply_tokens=200)
    except llm.BadAnswer:
        return kept, ModelCall(step=Step.REWRITE, prompt_version=PROMPT_NAME, seconds=0, outcome="bad_answer")
    outcome: Literal["ok", "bad_answer"] = "ok"
    result = kept
    try:
        said = ModelRewrite.model_validate(got.answer).question.strip()
        if said == question.strip():
            result = Rewrite(original=question, question=question, how=RewriteHow.UNCHANGED)
        elif said and _keeps_everything(question, said, context):
            result = Rewrite(original=question, question=said, how=RewriteHow.MODEL)
    except ValidationError:
        outcome = "bad_answer"
    call = ModelCall(step=Step.REWRITE, prompt_version=PROMPT_NAME, seconds=got.seconds,
                     prompt_tokens=got.prompt_tokens, reply_tokens=got.reply_tokens, outcome=outcome)  # fmt: skip
    return result, call


# ---------------------------------------------------------------------------------------------------------------------


def rewrite(
    turn: Turn, *, settings: Settings | None = None, chat: Chat = llm.chat_json
) -> tuple[Rewrite, tuple[ModelCall, ...]]:
    """The question as classification should read it, and the model call made (none unless code could not place a
    reference). `llm.ModelBusy` and `llm.ModelUnavailable` are not caught: the graph answers those."""
    question = turn.question
    unchanged = Rewrite(original=question, question=question, how=RewriteHow.UNCHANGED)
    if not turn.context or not refers_back(question):
        return unchanged, ()
    by_code = _by_code(question, turn.context)
    if by_code is not None:
        return by_code, ()
    if find_identifiers(question).named:
        return unchanged, ()  # it names its own record: a leaning word is not about the conversation
    result, call = _by_model(question, turn.context, settings or Settings(), chat)
    return result, (call,)
