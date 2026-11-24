"""The Assistant page (PD-9.12, ARCHITECTURE §17.8, DEC-77 (7)): ask about the records and read the answer with its
sources as links.

Everyone signed in may ask (DEC-29); what is admin-only on the screens stays admin-only in the answers (OPEN-30). The
question is posted with the security token; HTMX puts the answer at the top of the list, and a post without HTMX is
answered with a redirect, so Reload never asks again. The server keeps each sign-in's last answers and the records they
cited in memory only: never on disk, gone at sign-out or restart. One audit row per question holds who, when, the
intents, the kinds of answer and the records cited, never the question's or the answer's words.

The assistant reads through `assistant/live.py`, whose connections refuse every write, and asks the model only when
its rules cannot decide (one call at a time, DEC-68). Nothing here sends mail; a draft is for a person to copy.
"""

from __future__ import annotations

import hashlib
import re
import threading
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from datetime import datetime
from itertools import count
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from po_dashboard.assistant import replies
from po_dashboard.assistant.classify import WHICH_PO
from po_dashboard.assistant.contracts import (
    MAX_QUESTION,
    Answer,
    AnswerKind,
    Intent,
    PartAnswer,
    Role,
    SourceKind,
    SourceRef,
)
from po_dashboard.assistant.graph import Assistant, next_context
from po_dashboard.assistant.guards import TracingEnabled
from po_dashboard.assistant.live import LiveBackend
from po_dashboard.auth.service import audit
from po_dashboard.customers.keys import name_key, po_key
from po_dashboard.db.base import utcnow
from po_dashboard.db.customers import Customer, CustomerPO, SalesImport, SalesInvoice
from po_dashboard.db.ledger import PurchaseOrder, Vendor
from po_dashboard.models import llm
from po_dashboard.pages.common import CurrentUser, Db, client_address, context, render

router = APIRouter(prefix="/assistant")
KEEP = 10  # answers kept for each sign-in
SIGN_INS = 200  # sign-ins kept in memory at once; the one asked least recently is dropped first
_ids = count(1)
_start = threading.Lock()


@dataclass
class Shown:
    """One answer as the page shows it: the answer, each source with the address of its page, when it was asked."""

    answer: Answer
    links: list[tuple[str, str | None]]
    asked: datetime
    id: int = field(default_factory=lambda: next(_ids))


@dataclass(frozen=True)
class Waiting:
    """A "Which PO?" the assistant asked, and the question it was asked of (PD-9.15). In memory only, like the rest."""

    question: str


@dataclass
class Conversation:
    context: tuple[SourceRef, ...] = ()  # the records the next question may refer back to (DEC-67)
    waiting: Waiting | None = None  # the one thing remembered besides the records: a question waiting for its PO
    last_reply: str | None = None  # the catalog id of the last reply, when it was chat (GREETING_AGAIN)
    shown: deque[Shown] = field(default_factory=lambda: deque(maxlen=KEEP))  # newest first


class Conversations:
    """Each sign-in's conversation, in memory only, at most SIGN_INS of them, under `conversation_key`."""

    def __init__(self, limit: int = SIGN_INS) -> None:
        self._limit = limit
        self._by_key: OrderedDict[str, Conversation] = OrderedDict()
        self.lock = threading.Lock()

    def of(self, key: str) -> Conversation:
        with self.lock:
            found = self._by_key.pop(key, None) or Conversation()
            self._by_key[key] = found
            while len(self._by_key) > self._limit:
                self._by_key.popitem(last=False)
            return found

    def shown(self, key: str) -> list[Shown]:
        with self.lock:
            found = self._by_key.get(key)
            return list(found.shown) if found else []

    def drop(self, key: str) -> None:
        with self.lock:
            self._by_key.pop(key, None)

    def count(self) -> int:
        with self.lock:
            return len(self._by_key)


def _parts(request: Request) -> tuple[Assistant, Conversations]:
    """The app's one assistant over the live records, made on first use. Tests put a stub model in
    `app.state.assistant_chat`; otherwise the gateway's own call (`models/llm.py`) is used."""
    state = request.app.state
    with _start:
        if getattr(state, "assistant", None) is None:
            state.assistant_backend = LiveBackend(state.engine)
            chat = getattr(state, "assistant_chat", None) or llm.chat_json
            state.assistant = Assistant(state.assistant_backend, settings=state.settings, chat=chat)
            state.conversations = Conversations()
    return state.assistant, state.conversations


def conversation_key(request: Request) -> str:
    """A key only this sign-in has: a digest of its own random token. Not its row number, which SQLite gives again to
    the next sign-in once a signed-out row is deleted (DEF-029). Empty when there is no sign-in."""
    token = request.scope.get("state", {}).get("csrf_token") or ""
    return hashlib.sha256(token.encode()).hexdigest() if token else ""


def forget_sign_in(request: Request) -> None:
    """At sign-out: the sign-in's answers go with it."""
    conversations = getattr(request.app.state, "conversations", None)
    key = conversation_key(request)
    if conversations is not None and key:
        conversations.drop(key)


# ---------------------------------------------------------------------------------------------------------------------
# Each source, a link to its own page


def link_for(db: Session, source: SourceRef) -> str | None:
    """The page that shows a cited record, found by the same keys the app compares; None when it cannot be found."""
    match source.kind:
        case SourceKind.PO | SourceKind.PO_LINE:
            found = db.scalar(select(PurchaseOrder.id).where(func.lower(PurchaseOrder.po_number) == source.key.lower()))
            return f"/orders/{found}" if found else None
        case SourceKind.VENDOR:
            wanted = name_key(source.key)
            found = next((i for i, n in db.execute(select(Vendor.id, Vendor.name)) if name_key(n) == wanted), None)
            return f"/vendors/{found}" if found else None
        case SourceKind.CUSTOMER:
            found = db.scalar(select(Customer.id).where(Customer.name_key == name_key(source.key)))
            return f"/customers/{found}" if found else None
        case SourceKind.CUSTOMER_PO:
            query = select(CustomerPO.id).where(CustomerPO.po_key == po_key(source.key))
            if source.customer:
                query = query.join(Customer, Customer.id == CustomerPO.customer_id).where(
                    Customer.name_key == name_key(source.customer)
                )
            found = db.scalar(query.order_by(CustomerPO.revision.desc()).limit(1))
            return f"/customer-orders/{found}" if found else None
        case SourceKind.SALES_INVOICE:
            wanted = source.key.strip().lower()
            ids = list(db.scalars(select(SalesInvoice.id).where(SalesInvoice.invoice_key == wanted)))
            return f"/sales-invoices/{ids[0]}" if len(ids) == 1 else None
        case SourceKind.UPLOAD:
            found = db.scalar(
                select(SalesImport.id).where(SalesImport.file_name == source.key).order_by(SalesImport.id.desc())
            )
            return f"/sales-invoices/imports/{found}" if found else None
        case SourceKind.EMAIL:
            return f"/review/message/{source.record_id}"
        case _:
            return None


# ---------------------------------------------------------------------------------------------------------------------
# The waiting PO (PD-9.15, ARCHITECTURE §17.10)

_IDENTIFIER = re.compile(r"(?:po[\s#:-]*)?(?=[A-Za-z0-9-]*\d)[A-Za-z0-9][A-Za-z0-9-]*", re.IGNORECASE)
NONE_ON_RECORD = "No PO on record has the number {number}. Which PO did you mean?"
VENDOR_OR_CUSTOMER = "Is {number} a PO to a vendor or a customer PO?"


def _shorten(text: str) -> str:
    return text if len(text) <= 40 else text[:40] + "..."


def only_an_identifier(words: str) -> bool:
    """The whole message is one PO or customer PO number ("5001", "PO-AS-1", "CP-1001") and nothing else."""
    return bool(_IDENTIFIER.fullmatch(words.strip()))


def _on_record(db: Session, number: str) -> list[str]:
    """The kinds of PO that hold this number, found exactly after the same normalising as a PO number elsewhere:
    "po" for a purchase order to a vendor, one "customer" for each customer holding it."""
    wanted = po_key(number)
    found = ["po"] if any(po_key(n) == wanted for n in db.scalars(select(PurchaseOrder.po_number))) else []
    holders = db.scalars(select(CustomerPO.customer_id).where(CustomerPO.po_key == wanted).distinct())
    return found + ["customer"] * len(list(holders))


def _put_back(question: str, number: str, kind: str) -> str:
    """The waiting question asked again with the record: "Why is it late?" and PO 5001 give "Why is it late for PO
    5001?". Only the record the person gave is added; nothing is guessed (DEC-09)."""
    ends = question.rstrip()[-1:] if question.rstrip()[-1:] in "?.!" else ""
    base = question.rstrip().rstrip("?.!").rstrip()
    if kind == "customer":
        label = f"customer PO {number}"
    else:
        label = number if re.match(r"po\b|po[\s#:-]", number, re.IGNORECASE) else f"PO {number}"
    return f"{base} for {label}{ends}"[:MAX_QUESTION]


def _said(question: str, text: str) -> Answer:
    part = PartAnswer(intent=Intent.CLARIFY, kind=AnswerKind.CLARIFY, text=text)
    return Answer(question=question, question_used=question, parts=(part,))


def _waiting_after(answer: Answer) -> Waiting | None:
    """"Which PO?" is the only question the assistant waits on: one CLARIFY part that asks for a PO, no record named."""
    if len(answer.parts) == 1 and answer.parts[0].kind is AnswerKind.CLARIFY and answer.parts[0].text in WHICH_PO:
        return Waiting(answer.question_used)
    return None


# ---------------------------------------------------------------------------------------------------------------------


def _page(request: Request, user: CurrentUser, *, error: str | None = None, question: str = "",
          status: int = 200) -> HTMLResponse:  # fmt: skip
    _, conversations = _parts(request)
    answers = conversations.shown(conversation_key(request))
    return render(request, "assistant.html", user, status=status, answers=answers, error=error, question=question,
                  longest=MAX_QUESTION)  # fmt: skip


@router.get("", response_class=HTMLResponse)
def page(request: Request, user: CurrentUser) -> HTMLResponse:
    return _page(request, user)


def _refused(request: Request, user: CurrentUser, message: str, question: str, status: int) -> Response:
    """A question that cannot be asked: the message beside the box (HTMX), or the page again with it."""
    if request.headers.get("hx-request"):
        templates: Jinja2Templates = request.app.state.templates
        return templates.TemplateResponse(
            request, "_assistant_error.html", context(request, me=user, error=message), status_code=status,
            headers={"HX-Retarget": "#ask-error", "HX-Reswap": "innerHTML"},
        )  # fmt: skip
    return _page(request, user, error=message, question=question, status=status)


@router.post("", response_class=HTMLResponse, response_model=None)
def ask(request: Request, db: Db, user: CurrentUser, question: Annotated[str, Form(max_length=20000)] = "") -> Response:
    words = question.strip()
    if not words:
        return _refused(request, user, replies.EMPTY_MESSAGE, question, 400)
    if len(words) > MAX_QUESTION:
        return _refused(request, user, f"Keep the question to {MAX_QUESTION:,} characters.", question[:MAX_QUESTION],
                        400)  # fmt: skip
    bot, conversations = _parts(request)
    conversation = conversations.of(conversation_key(request))
    waiting = conversation.waiting
    asked, answer, keeps_waiting = words, None, False
    if waiting is not None and only_an_identifier(words):
        kinds = _on_record(db, words.strip())
        shown_number = _shorten(words.strip())
        if not kinds:
            answer, keeps_waiting = _said(words, NONE_ON_RECORD.format(number=shown_number)), True
        elif len(kinds) > 1:
            answer, keeps_waiting = _said(words, VENDOR_OR_CUSTOMER.format(number=shown_number)), True
        else:
            asked = _put_back(waiting.question, words.strip(), kinds[0])
    thread = f"page-{next(_ids)}"
    if answer is None:
        try:
            answer = bot.ask(asked, Role(user.role), thread=thread, context=conversation.context,
                             last_reply=conversation.last_reply)  # fmt: skip
        except TracingEnabled as problem:
            return _refused(request, user, str(problem), question, 503)
        finally:
            bot.forget(thread)
    shown = Shown(answer, [(s.label, link_for(db, s)) for s in answer.sources], utcnow())
    reply_id = answer.parts[0].reply_id if len(answer.parts) == 1 else None
    with conversations.lock:
        conversation.context = () if reply_id == replies.START_OVER else next_context(answer, conversation.context)
        # Still waiting after a miss or a number that fits two; any other message clears the wait.
        conversation.waiting = waiting if keeps_waiting else _waiting_after(answer)
        conversation.last_reply = reply_id
        conversation.shown.appendleft(shown)
    audit(db, "assistant.ask", user, "assistant", client_address(request), after={
        "intents": [p.intent.value if p.intent else None for p in answer.parts],
        "kinds": [p.kind.value for p in answer.parts],
        "records": [s.label for s in answer.sources][:50],
        "model_calls": len(answer.trace.model_calls),
        **({"reply": reply_id} if reply_id else {}),
    })  # fmt: skip
    db.commit()
    if request.headers.get("hx-request"):
        templates: Jinja2Templates = request.app.state.templates
        return templates.TemplateResponse(request, "_assistant_answer.html", context(request, me=user, shown=shown))
    return RedirectResponse("/assistant", status_code=303)
