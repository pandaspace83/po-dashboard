"""The silent record (DEC-115 (6), DEC-96): for each kind of document, what the app would have accepted by itself, set
beside what a person did. Counts only, worked out when the page is opened; nothing here accepts anything.

A document counts when it had nothing to check at the moment it was read (`clean_when_read`). The person's side:

- `agreed`: a person opened it and accepted it exactly as read, and the entry is still there;
- `corrected`: accepted with a field changed, or accepted and its entry removed later: the app would have been wrong;
- `refused`: rejected, or filed as holding no order facts: the app would have been wrong;
- `in_bulk`: accepted by "Accept all clean documents", so nobody read it. It proves nothing and is counted apart;
- `waiting`: nobody has decided yet. A copy filed because its twin was accepted is left out."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.db.ledger import Acknowledgement, Invoice, Shipment
from po_dashboard.db.mail import Extraction
from po_dashboard.extraction.accept import COPY_NOTE

KINDS = {"purchase_order": "Our purchase orders", "order_acknowledgement": "Acknowledgements",
         "shipment_notice": "Shipment notices", "invoice": "Invoices"}  # fmt: skip


@dataclass
class Kind:
    title: str
    clean: int = 0
    agreed: int = 0
    corrected: int = 0
    refused: int = 0
    in_bulk: int = 0
    waiting: int = 0
    flagged: int = 0  # read, and left to a person because something needed a check

    @property
    def judged(self) -> int:
        return self.agreed + self.corrected + self.refused


def kinds(db: Session) -> list[Kind]:
    """One row for each kind of document read since the record began, in a fixed order."""
    kept = {
        (kind, entry_id, document_id)
        for kind, table in (("ack", Acknowledgement), ("shipment", Shipment), ("invoice", Invoice))
        for entry_id, document_id in db.execute(
            select(table.id, table.source_document_id).where(table.source_document_id.is_not(None))
        )
    }
    found = {name: Kind(title) for name, title in KINDS.items()}
    rows = db.execute(
        select(
            Extraction.doc_type, Extraction.clean_when_read, Extraction.review_state, Extraction.fields_changed,
            Extraction.accepted_in_bulk, Extraction.entry_kind, Extraction.entry_id, Extraction.document_id,
            Extraction.review_note, Extraction.po_id,
        ).where(Extraction.clean_when_read.is_not(None), Extraction.doc_type.in_(KINDS),
                Extraction.review_state.is_not(None), Extraction.review_state != "superseded")
    )  # fmt: skip
    for r in rows:
        kind = found[r.doc_type]
        if not r.clean_when_read:
            kind.flagged += 1
            continue
        if r.review_state == "rejected" and (r.review_note or "").startswith(COPY_NOTE):
            continue
        kind.clean += 1
        if r.review_state in ("waiting", "unmatched"):
            kind.waiting += 1
        elif r.review_state != "accepted":
            kind.refused += 1
        elif r.fields_changed or not (
            r.po_id is not None if r.entry_kind == "po" else (r.entry_kind, r.entry_id, r.document_id) in kept
        ):
            kind.corrected += 1
        elif r.accepted_in_bulk:
            kind.in_bulk += 1
        else:
            kind.agreed += 1
    return [k for k in found.values() if k.clean or k.flagged]
