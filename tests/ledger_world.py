"""A made-up ledger with every date fixed, for the measures and the assistant's live adapter (PD-9.9, PD-9.10).

Rows are written directly, so an acknowledgement, a shipment or an invoice carries the day the test says. Times are
noon UTC, the same calendar day in every office time zone from UTC-11 to UTC+11. All names and numbers are invented
(DEC-13)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from decimal import Decimal

from sqlalchemy.orm import Session

from po_dashboard.db.ledger import (
    AckLine,
    Acknowledgement,
    Invoice,
    InvoiceLine,
    POLine,
    PromisedDateHistory,
    PurchaseOrder,
    Shipment,
    ShipmentLine,
    Vendor,
)
from po_dashboard.db.mail import Mailbox, SourceDocument, SourceMessage

D = Decimal


def at(day: str) -> datetime:
    return datetime.combine(date.fromisoformat(day), time(12), tzinfo=UTC)


class Ledger:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._mailbox: Mailbox | None = None
        self._messages = 0

    def vendor(self, name: str, email: str | None = None, contact: str | None = None) -> Vendor:
        made = Vendor(name=name, contact_email=email, contact_name=contact)
        self.db.add(made)
        self.db.flush()
        return made

    def po(
        self, number: str, vendor: Vendor, sent: str | None, *lines: tuple[str, str, str]
    ) -> tuple[PurchaseOrder, list[int]]:
        """`lines` are (item, quantity, unit price)."""
        made = PurchaseOrder(po_number=number, vendor_id=vendor.id, currency="USD",
                             date_sent=date.fromisoformat(sent) if sent else None)  # fmt: skip
        self.db.add(made)
        self.db.flush()
        ids = []
        for n, (item, qty, price) in enumerate(lines, start=1):
            line = POLine(po_id=made.id, line_no=n, item=item, ordered_qty=D(qty), unit="EA", unit_price=D(price))
            self.db.add(line)
            self.db.flush()
            ids.append(line.id)
        return made, ids

    def email(self, received: str, subject: str = "Order update") -> int:
        """A stored email with one document; returns the document's id."""
        if self._mailbox is None:
            self._mailbox = Mailbox(address="purchasing@racespec.example.com", provider="folder")
            self.db.add(self._mailbox)
            self.db.flush()
        self._messages += 1
        n = self._messages
        message = SourceMessage(mailbox_id=self._mailbox.id, folder="INBOX", provider_id=f"m{n}", subject=subject,
                                received_at=at(received), raw_path=f"raw/{n}.eml", content_hash=f"{n:064d}",
                                size=100)  # fmt: skip
        self.db.add(message)
        self.db.flush()
        document = SourceDocument(message_id=message.id, filename="body.txt", kind="body", stored_path=f"raw/{n}.eml",
                                  content_hash=f"{n:064d}", size=100, state="read")  # fmt: skip
        self.db.add(document)
        self.db.flush()
        return document.id

    def ack(self, po: PurchaseOrder, day: str, rows: dict[int, tuple[str | None, str | None]],
            document: int | None = None, price: str | None = None) -> Acknowledgement:  # fmt: skip
        """`rows` maps a line id to (promised date, confirmed quantity)."""
        made = Acknowledgement(po_id=po.id, accepted_at=at(day), source_document_id=document)
        self.db.add(made)
        self.db.flush()
        for line_id, (promised, confirmed) in rows.items():
            when = date.fromisoformat(promised) if promised else None
            self.db.add(AckLine(ack_id=made.id, po_line_id=line_id, confirmed_qty=D(confirmed) if confirmed else None,
                                confirmed_price=D(price) if price else None, promised_date=when))  # fmt: skip
            if when is not None:
                self.db.add(PromisedDateHistory(po_line_id=line_id, promised_date=when, ack_id=made.id,
                                                recorded_at=at(day)))  # fmt: skip
        self.db.flush()
        return made

    def ship(self, po: PurchaseOrder, day: str, rows: dict[int, str], eta: str | None = None,
             document: int | None = None) -> Shipment:  # fmt: skip
        made = Shipment(po_id=po.id, shipped_at=date.fromisoformat(day), accepted_at=at(day),
                        eta=date.fromisoformat(eta) if eta else None, source_document_id=document)  # fmt: skip
        self.db.add(made)
        self.db.flush()
        for line_id, qty in rows.items():
            self.db.add(ShipmentLine(shipment_id=made.id, po_line_id=line_id, qty=D(qty)))
        self.db.flush()
        return made

    def invoice(self, po: PurchaseOrder, number: str, day: str, rows: dict[int, tuple[str, str]],
                document: int | None = None) -> Invoice:  # fmt: skip
        """`rows` maps a line id to (quantity, price)."""
        made = Invoice(po_id=po.id, invoice_number=number, invoice_date=date.fromisoformat(day), accepted_at=at(day),
                       source_document_id=document)  # fmt: skip
        self.db.add(made)
        self.db.flush()
        for line_id, (qty, price) in rows.items():
            self.db.add(InvoiceLine(invoice_id=made.id, po_line_id=line_id, qty=D(qty), price=D(price)))
        self.db.flush()
        return made

    def close(self, line_id: int, reason: str, day: str) -> None:
        line = self.db.get(POLine, line_id)
        assert line is not None
        line.closed_reason, line.closed_at, line.close_note = reason, at(day), "Made-up note"
        self.db.flush()
