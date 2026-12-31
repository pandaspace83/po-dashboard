"""The extractor: reads one queued document at a time with the model (DEC-54, ARCHITECTURE section 6.1).

A model call is never inside a transaction. The row is claimed, the text is read and the call is made with no lock
held, and the answer is stored in one short write. What happens to a failure:

- the model server cannot be reached: the row goes back to `queued` and the try is not counted; documents wait;
- a timeout or a server error: tried again after 1, 5 and 30 minutes, then `failed`;
- a reply that cannot be used (not the schema, or cut off): `failed` at once, because the same text gives the same one.

`last_error` is fixed words, never document text (DEC-13)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast

from sqlalchemy import Engine, update
from sqlalchemy.orm import Session

from po_dashboard.config import Settings
from po_dashboard.db.base import utcnow
from po_dashboard.db.mail import Extraction, SourceDocument, SourceMessage
from po_dashboard.extraction import again, line_numbers, matcher, queue, schema, stored, window
from po_dashboard.extraction import party as parties
from po_dashboard.extraction.validate import has_planted_instruction
from po_dashboard.intake.store import FileStore
from po_dashboard.ledger.errors import LedgerError
from po_dashboard.models import llm

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult

log = logging.getLogger("po_dashboard.extractor")

# What the Failed list shows. Fixed words: nothing here can carry document text.
NO_TEXT = "the document has no text to read"
BAD_ANSWER = "the model's answer could not be used"
NO_ANSWER = "the model server gave no answer"
GAVE_UP = f"{NO_ANSWER}, even after {queue.MAX_ATTEMPTS} tries"


@dataclass(frozen=True)
class Outcome:
    kind: str  # idle, done, retry, failed, model_down
    extraction_id: int | None = None


class Extractor:
    def __init__(
        self, engine: Engine, store: FileStore, settings: Settings, *,
        extract: Callable[..., llm.Extraction], now: Callable[[], datetime] = utcnow,
        read_party: Callable[..., dict[str, Any]] | None = None,
    ) -> None:  # fmt: skip
        """`extract` is the model call, always passed in: the app passes `llm.extract`, and no test can reach a real
        model by forgetting to. `read_party` is the second question, about one of our own POs (DEC-115); without it
        a PO's vendor comes from the addresses alone."""
        self.engine, self.store, self.settings, self.extract, self.now = engine, store, settings, extract, now
        self.read_party = read_party

    def recover(self) -> int:
        """At start: a row a crash left `running` goes back to `queued`."""
        return queue.recover_running(self.engine)

    def run_once(self) -> Outcome:
        """Claim the oldest due row and read it. Returns what happened; `idle` means nothing was due."""
        found = queue.claim(self.engine, self.now())
        if found is None:
            return Outcome("idle")
        with Session(self.engine) as db:
            row = db.get(Extraction, found)
            document = db.get(SourceDocument, row.document_id) if row else None
            if row is None or document is None or not document.text_path:
                return self._settle(found, "failed", NO_TEXT)
            model, attempts, text_path = row.model, row.attempts, document.text_path
        try:
            fitted = window.fit(self.store.read(text_path).decode("utf-8", errors="replace"))
        except OSError:
            return self._settle(found, "failed", NO_TEXT)
        try:
            result = self.extract(self.settings, fitted.text, model=model)  # no lock, no transaction (may take minutes)
        except llm.ModelUnavailable:
            return self._settle(found, "queued", None, count_try=False, kind="model_down")
        except llm.BadAnswer:
            return self._settle(found, "failed", BAD_ANSWER)
        except llm.ModelError:
            again = queue.next_retry(attempts, self.now())
            if again is None:
                return self._settle(found, "failed", GAVE_UP)
            return self._settle(found, "queued", NO_ANSWER, retry_at=again, kind="retry")
        except Exception as problem:  # a bug in the call, not in the document: fail it once and say what kind
            log.warning("extraction %s: %s", found, type(problem).__name__)
            return self._settle(found, "failed", f"could not be read ({type(problem).__name__})"[:200])
        try:
            party = self._party(found, result.answer, fitted, model)
        except llm.ModelUnavailable:
            return self._settle(found, "queued", None, count_try=False, kind="model_down")
        except llm.ModelError:  # busy: the document is read again later; after the last try a person names the vendor
            again_at = queue.next_retry(attempts, self.now())
            if again_at is not None:
                return self._settle(found, "queued", NO_ANSWER, retry_at=again_at, kind="retry")
            party = None
        return self._store(found, result, fitted, party)

    # ---- our own POs: who they are addressed to (DEC-115)

    def _party(
        self, found: int, answer: dict[str, Any], fitted: window.Windowed, model: str
    ) -> parties.Party | None:
        """The vendor one of our own POs names, checked against its text. Asked only for a PO the company sent; an
        answer that cannot be used leaves the vendor to the addresses, or to a person."""
        if self.read_party is None or answer.get("doc_type") != "purchase_order" or not answer.get("po_number"):
            return None
        with Session(self.engine) as db:
            _, message = self._source(db, found)
            if not matcher.from_company(message, matcher.own_domain_of(db, message)):
                return None
            came = stored.origin(db, self.store, message)
        try:
            said = self.read_party(self.settings, fitted.text, model=model)
            party = parties.checked(said, fitted.text, came.company)
        except llm.BadAnswer:
            return None
        except llm.ModelError:  # not reachable, or busy: the caller tries again
            raise
        except Exception as problem:
            log.warning("the vendor of %s: %s", found, type(problem).__name__)
            return None
        if party is None:
            return None
        sent = came.sent_on.isoformat() if came.sent_on else None
        return replace(party, sent_on=sent, email=parties.address_of(party, came.sent_to))

    def _learn(self, found: int, answer: dict[str, Any], fitted: window.Windowed, party: parties.Party) -> None:
        """Save the PO's vendor, or what a known one lacks, with nobody asked (DEC-115 (1)): only from a message proven
        to come from inside the company, only from a PO the company issued, never from text with planted words."""
        with Session(self.engine) as db:
            document, message = self._source(db, found)
            came = stored.origin(db, self.store, message)
            lines = [x for x in answer.get("lines") or [] if isinstance(x, dict)]
            if not came.proven or not party.ours or not lines or has_planted_instruction(fitted.text):
                return
            db.rollback()
            db.connection().exec_driver_sql("BEGIN IMMEDIATE")
            try:
                parties.learn(db, party, came.sent_to, document_id=document.id)
                db.commit()
            except LedgerError:  # a name or an address the records refuse: a person sees the PO instead
                db.rollback()

    def _source(self, db: Session, found: int) -> tuple[SourceDocument, SourceMessage]:
        row = db.get(Extraction, found)
        document = db.get(SourceDocument, row.document_id) if row else None
        message = db.get(SourceMessage, document.message_id) if document else None
        if document is None or message is None:
            raise LookupError("the document is gone")
        return document, message

    # ---- writing the result: one short transaction each

    def _store(
        self, found: int, result: llm.Extraction, fitted: window.Windowed, party: parties.Party | None
    ) -> Outcome:
        # DEC-80 (5): a line number the document does not print is cleared before matching; the reply is kept as it came
        cleared = line_numbers.without_unprinted(result.answer, fitted.text)
        answer = cleared if cleared is not None else result.answer
        doc_type, po_number = answer.get("doc_type"), answer.get("po_number")
        try:
            if party is not None:
                self._learn(found, answer, fitted, party)
            decision = self._match(found, answer, fitted, party)  # plain code, no model: a read, then one short write
        except Exception as problem:  # a bug in matching, not in the document: fail it once and say what kind
            log.warning("matching %s: %s", found, type(problem).__name__)
            return self._settle(found, "failed", f"could not be matched ({type(problem).__name__})"[:200])
        values: dict[str, Any] = dict(
            state="done", answer=schema.dump_answer(cleared) if cleared is not None else result.raw,
            model_answer=result.raw if cleared is not None else None,
            doc_type=doc_type if doc_type in schema.DOC_TYPES else None,
            po_number=str(po_number)[:100] if isinstance(po_number, str) and po_number.strip() else None,
            seconds=result.seconds, prompt_tokens=result.prompt_tokens, reply_tokens=result.reply_tokens,
            provider=result.call.provider, cache_read_tokens=result.call.cache_read_tokens,
            cache_write_tokens=result.call.cache_write_tokens, retries=result.call.retries,
            request_id=result.call.request_id, stop_reason=(result.call.stop_reason or "")[:30] or None,
            finished_at=self.now(), next_attempt_at=None,
            last_error=None, flags=decision.flags_json(), review_state=decision.review_state,
            po_id=decision.po_id, vendor_id=decision.vendor_id, party=parties.dump(party),
            clean_when_read=decision.review_state == matcher.WAITING and not again.has_checks(decision.flags_json()),
        )  # fmt: skip
        return self._write(found, values, Outcome("done", found))

    def _match(
        self, found: int, answer: dict[str, Any], fitted: window.Windowed, party: parties.Party | None
    ) -> matcher.Decision:
        """Find the PO, the vendor and the lines and compute the flags (DEC-71), on the text the model was given."""
        with Session(self.engine) as db:
            document, message = self._source(db, found)
            return stored.match(
                db, self.store, message, document, answer, fitted, today=self.now().date(), own_id=found, party=party
            )

    def _settle(
        self, found: int, state: str, error: str | None, *, count_try: bool = True,
        retry_at: datetime | None = None, kind: str | None = None,
    ) -> Outcome:  # fmt: skip
        values: dict[str, Any] = dict(state=state, last_error=error, next_attempt_at=retry_at)
        if state == "failed":
            values["finished_at"] = self.now()
        if not count_try:
            values["attempts"] = Extraction.attempts - 1
        outcome = Outcome(kind or ("failed" if state == "failed" else "retry"), found)
        return self._write(found, values, outcome)

    def _write(self, found: int, values: dict[str, Any], outcome: Outcome) -> Outcome:
        with Session(self.engine) as db:
            db.connection().exec_driver_sql("BEGIN IMMEDIATE")
            changed = cast(
                "CursorResult[Any]",
                db.execute(
                    update(Extraction)
                    .where(Extraction.id == found, Extraction.state == "running")
                    .values(**values, version=Extraction.version + 1)
                ),
            )  # only a row this extractor still holds
            db.commit()
        if changed.rowcount != 1:  # a person dismissed or retried it meanwhile: leave their change alone
            return Outcome("idle", found)
        return outcome
