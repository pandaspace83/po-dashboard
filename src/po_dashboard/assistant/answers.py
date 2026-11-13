"""The evidence check and the words of an answer (ARCHITECTURE §17.2; DEC-69).

An answer is evidence, or it says "Insufficient information in the current data" and what would settle it. Stage 1
writes every answer from a template: figures and identifiers are already in the findings, copied from backend rows, and
no model wording is used. A confirmed discrepancy is kept apart from a preliminary alert, and what is missing, in
conflict or not covered is said.
"""

from __future__ import annotations

from po_dashboard.assistant.classify import CHANGE_WORDS
from po_dashboard.assistant.contracts import (
    BUSY,
    INSUFFICIENT,
    ONE_AT_A_TIME,
    AnswerKind,
    Draft,
    Evidence,
    Finding,
    Intent,
    Level,
    Part,
    PartAnswer,
    Reason,
    Role,
    WorkflowResult,
)

NOT_A_CHANGE = (
    "I can only read and explain: I never change a record or send mail. Make the change on its page, or ask me to "
    "draft a message for you to send."
)
OUTSIDE = (
    "That is outside the records I can read: POs, vendors, customer POs, sales invoices, QuickBooks uploads, "
    "reconciliation and flags."
)
ADMIN_ONLY = "Only an admin can see the audit trail, the people list and mailbox details."
NOT_READ = (
    "I do not read the audit trail, the people list or mailbox details; an admin opens them from their own pages."
)
UNAVAILABLE = (
    "The model that reads questions is not running on this Mac. Questions that name a PO, a customer PO or an invoice "
    "can still be answered; this one needs the model. Start Ollama and ask again."
)


def enough(part: Part, result: WorkflowResult) -> bool:
    """The evidence check: an answer needs findings, and a draft needs its text. Anything less is INSUFFICIENT."""
    if not result.evidence.findings:
        return False
    return result.draft is not None if part.intent is Intent.DRAFT else True


def _facts(findings: tuple[Finding, ...], level: Level) -> list[str]:
    return [f"- {f.text}" for f in findings if f.level is level]


def _sources(findings: tuple[Finding, ...]) -> str:
    seen = dict.fromkeys(s.label for f in findings for s in f.sources)
    return "Sources: " + "; ".join(seen)


def _draft_text(draft: Draft) -> str:
    out = ["DRAFT: not sent. Edit it, then send it from your own mail.", f"To: {draft.to or '(no contact on file)'}",
           f"Subject: {draft.subject}", "", draft.body.rstrip()]  # fmt: skip
    if draft.unfilled:
        out += ["", "Not filled in: " + "; ".join(draft.unfilled) + "."]
    return "\n".join(out)


def _tail(evidence: Evidence) -> list[str]:
    out: list[str] = []
    if evidence.conflicts:
        out += ["", "Records that disagree (reported, not settled):", *[f"- {c}" for c in evidence.conflicts]]
    if evidence.missing:
        out += ["", "Missing from the records:", *[f"- {m}" for m in evidence.missing]]
    if evidence.limits:
        out += ["", "Also note:", *[f"- {m}" for m in evidence.limits]]
    return out


def answer_part(part: Part, result: WorkflowResult) -> PartAnswer:
    """One part's answer: the findings with their sources, or INSUFFICIENT naming what would settle it."""
    evidence = result.evidence
    if not enough(part, result):
        text = (
            INSUFFICIENT
            + ": "
            + (
                " ".join(evidence.missing)
                if evidence.missing
                else "the records I can read do not answer this question."
            )
        )
        if evidence.limits:
            text += "\n\nAlso note:\n" + "\n".join(f"- {m}" for m in evidence.limits)
        return PartAnswer(intent=part.intent, kind=AnswerKind.INSUFFICIENT, text=text, limits=evidence.limits,
                          missing=evidence.missing, conflicts=evidence.conflicts)  # fmt: skip
    findings = evidence.findings
    lines: list[str] = _facts(findings, Level.FACT)
    for level, heading in (
        (Level.CONFIRMED, "Confirmed discrepancies:"),
        (Level.PRELIMINARY, "Preliminary alerts (not confirmed):"),
    ):
        found = _facts(findings, level)
        if found:
            lines += ["", heading, *found] if lines else [heading, *found]
    out = [*lines, *_tail(evidence)]
    if result.draft is not None:
        out += ["", _draft_text(result.draft)]
    out += ["", _sources(findings)]
    return PartAnswer(intent=part.intent, kind=AnswerKind.ANSWER, text="\n".join(out).strip(), findings=findings,
                      draft=result.draft, limits=evidence.limits, missing=evidence.missing,
                      conflicts=evidence.conflicts)  # fmt: skip


def refusal(part: Part, role: Role, admin_only: bool = False) -> PartAnswer:
    """UNSUPPORTED, said in words: a change or sending, something outside the records, or admin-only data."""
    if admin_only:
        text = ADMIN_ONLY if role is Role.BUYER else NOT_READ
    elif Reason.CHANGE_WORDS in part.reasons or CHANGE_WORDS.search(part.words):
        text = NOT_A_CHANGE
    else:
        text = OUTSIDE
    return PartAnswer(intent=Intent.UNSUPPORTED, kind=AnswerKind.REFUSED, text=text)


def clarification(part: Part) -> PartAnswer:
    return PartAnswer(intent=Intent.CLARIFY, kind=AnswerKind.CLARIFY, text=" ".join(part.missing))


def one_at_a_time() -> PartAnswer:
    return PartAnswer(intent=None, kind=AnswerKind.ONE_AT_A_TIME, text=ONE_AT_A_TIME + ".")


def busy() -> PartAnswer:
    return PartAnswer(intent=None, kind=AnswerKind.BUSY, text=BUSY)


def unavailable() -> PartAnswer:
    return PartAnswer(intent=None, kind=AnswerKind.UNAVAILABLE, text=UNAVAILABLE)
