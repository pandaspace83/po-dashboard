"""Looking again at a document that was already read (DEC-115 (4) and (5), DEC-93 (1)). Plain code, no model call: the
stored answer goes through the same matching and checks as on the day it was read, against the records as they are now.

- `Rematcher`: an Unmatched document is tried again after a new PO, vendor domain or approved part number arrives, and
  one waiting on an unknown part number is checked again. It accepts nothing and never touches one a person has already
  dealt with.
- `accept_clean`: one press by a person accepts the documents on the page that have nothing to check (DEC-08 stands: a
  person presses it). Each one is checked again just before it is accepted, because an earlier one in the same press
  may have changed the PO: two invoices can each be right alone and bill too much together."""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import Engine, and_, func, or_, select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from po_dashboard.auth.service import audit
from po_dashboard.db.base import utcnow
from po_dashboard.db.ledger import PurchaseOrder, VendorDomain, VendorPart
from po_dashboard.db.mail import Extraction, SourceDocument, SourceMessage
from po_dashboard.db.models import AppUser
from po_dashboard.extraction import accept, matcher, party, review, schema, stored, window
from po_dashboard.extraction.validate import CHECK, VENDOR_PART
from po_dashboard.intake.store import FileStore
from po_dashboard.ledger import vendor_parts
from po_dashboard.ledger.errors import LedgerError

log = logging.getLogger("po_dashboard.extractor")


def decide_again(
    db: Session, store: FileStore, row: Extraction, today: date, force_po_id: int | None = None
) -> matcher.Decision | None:
    """What the matcher says about this document now, or None when its text or answer is gone."""
    document = db.get(SourceDocument, row.document_id)
    message = db.get(SourceMessage, document.message_id) if document else None
    if document is None or message is None or not document.text_path or not row.answer:
        return None
    try:
        answer = schema.parse_answer(row.answer)
        fitted = window.fit(store.read(document.text_path).decode("utf-8", errors="replace"))
    except (schema.NotAnAnswer, OSError, ValueError):
        return None
    return stored.match(db, store, message, document, answer, fitted, today=today, own_id=row.id,
                        party=party.load(row.party), again=True, force_po_id=force_po_id)  # fmt: skip


# ---- Unmatched documents, tried again


class Rematcher:
    """Tries Unmatched documents again, only when the records they are matched against have changed."""

    def __init__(self, engine: Engine, store: FileStore) -> None:
        self.engine, self.store = engine, store
        self._seen: tuple[Any, ...] | None = None

    def _records(self, db: Session) -> tuple[Any, ...]:
        """Changes when a PO or a vendor domain is added or removed, or a part number is approved or removed."""
        found: list[Any] = []
        for table in (PurchaseOrder, VendorDomain):
            found += db.execute(select(func.count(), func.max(table.id)).select_from(table)).one()
        approved = select(func.count(), func.max(VendorPart.decided_at)).where(
            VendorPart.state == vendor_parts.APPROVED
        )
        return (*found, *db.execute(approved).one())

    def run_if_changed(self) -> int:
        """How many documents found their PO. Always looks once after a start."""
        with Session(self.engine) as db:
            records = self._records(db)
            if records == self._seen:
                return 0
            ids = list(
                db.scalars(
                    select(Extraction.id).where(
                        Extraction.state == "done",
                        or_(
                            Extraction.review_state == matcher.UNMATCHED,
                            # waiting on a part number: an approved (or a removed) one changes what it says
                            and_(Extraction.review_state == matcher.WAITING, or_(
                                Extraction.flags.contains('"line_unassigned"'),
                                Extraction.flags.contains(f'"{VENDOR_PART}"'))),
                        ),
                    ).order_by(Extraction.id)
                )
            )  # fmt: skip
        moved = 0
        for ident in ids:
            try:
                moved += self._one(ident)
            except OperationalError:  # the database is busy: the whole look is tried again in a few seconds
                raise
            except Exception as problem:  # one document must not hold back the others, or be tried without end
                log.warning("matching %s again: %s", ident, type(problem).__name__)
        self._seen = records
        if moved:
            log.info("matched again: %s documents found their PO", moved)
        return moved

    def _one(self, ident: int) -> bool:
        with Session(self.engine) as db:
            row = db.get(Extraction, ident)
            if row is None or row.review_state not in (matcher.UNMATCHED, matcher.WAITING):
                return False
            version, before, today = row.version, row.review_state, utcnow().date()
            found = decide_again(db, self.store, row, today)
            if before == matcher.WAITING:
                if found is not None and found.po_id != row.po_id:  # a person attached it to its PO: that stands
                    found = decide_again(db, self.store, row, today, force_po_id=row.po_id)
                if found is None or found.review_state != before or found.po_id != row.po_id or (
                    found.flags_json() == row.flags
                ):  # fmt: skip
                    return False
            elif found is None or not (
                found.review_state == matcher.WAITING or any(f.flag == matcher.PO_RECORDED for f in found.flags)
            ):
                return False
            db.rollback()  # the look is over; the write below is its own short transaction
            db.connection().exec_driver_sql("BEGIN IMMEDIATE")
            changed = db.execute(
                update(Extraction)
                .where(
                    Extraction.id == ident, Extraction.version == version, Extraction.review_state == before
                )
                .values(review_state=found.review_state, po_id=found.po_id, vendor_id=found.vendor_id,
                        flags=found.flags_json(), version=version + 1)
            )  # fmt: skip
            if getattr(changed, "rowcount", 0) != 1:  # a person acted on it meanwhile: their choice stands
                db.rollback()
                return False
            audit(db, "extraction.rematch", None, f"extraction:{ident}", before={"state": before},
                  after={"state": found.review_state, "po_id": found.po_id})  # fmt: skip
            db.commit()
            return True


# ---- documents with nothing to check


def has_checks(raw: str | None) -> bool:
    """Whether a stored flag list holds anything a person must look at (a note does not count)."""
    return any(not isinstance(f, dict) or f.get("level") != "note" for f in json.loads(raw)) if raw else False


def looks_clean(row: Extraction) -> bool:
    """For the list: worth offering, by what was stored when the document was read. `accept_clean` checks again."""
    if row.state != "done" or row.review_state != matcher.WAITING or has_checks(row.flags):
        return False
    return row.doc_type in ("order_acknowledgement", "shipment_notice", "invoice", "purchase_order")


def form_of(answer: Mapping[str, Any]) -> dict[str, str]:
    """What the Review page would post for this document with nothing edited."""
    form = {f"f_{name}": review.shown(answer.get(name)) for name in schema.TOP_FIELDS
            if name not in ("doc_type", "lines", "charges")}  # fmt: skip
    for i, line in enumerate(x for x in answer.get("lines") or [] if isinstance(x, Mapping)):
        form |= {f"line_{i}_{key}": review.shown(line.get(key)) for key in schema.LINE_FIELDS}
    for i, charge in enumerate(x for x in answer.get("charges") or [] if isinstance(x, Mapping)):
        form |= {f"charge_{i}_{key}": review.shown(charge.get(key)) for key in ("kind", "label", "amount")}
    return form


@dataclass(frozen=True)
class Pressed:
    accepted: int
    left: int  # still waiting: something changed since the page was shown, or the entry could not be made


def accept_clean(
    db: Session, store: FileStore, shown: Sequence[tuple[int, int]], actor: AppUser, client_address: str | None,
    today: date | None = None,
) -> Pressed:  # fmt: skip
    """Accept each (extraction id, version) the page showed as having nothing to check, oldest first, one transaction
    each: one that cannot be accepted stays for a person and does not hold back the others."""
    accepted = left = 0
    for ident, version in sorted(shown):
        row = db.get(Extraction, ident)
        if row is None or row.review_state != matcher.WAITING:
            continue  # accepted by someone else, or filed as a copy of one accepted a moment ago
        found = decide_again(db, store, row, today or utcnow().date()) if looks_clean(row) else None
        if (
            found is None or found.review_state != matcher.WAITING or found.po_id != row.po_id
            or found.vendor_id != row.vendor_id or any(f.level == CHECK for f in found.flags)
        ):  # fmt: skip
            left += 1
            continue
        try:
            accept.accept(db, ident, version, form_of(schema.parse_answer(row.answer or "")), actor, client_address)
            row.accepted_in_bulk = True
            audit(db, "extraction.accept_clean", actor, f"extraction:{ident}", client_address)
            db.commit()
            accepted += 1
        except LedgerError:
            db.rollback()
            left += 1
    return Pressed(accepted, left)
