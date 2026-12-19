"""The live adapter: the assistant's read interface over the app's own database (ARCHITECTURE §17.1, §17.4; DEC-77 (3)).

Every method calls the read functions the pages use and copies their results into the rows of `backend.py`, so an
answer can say only what a page would. Reading goes through an engine of its own on the same database file, and every
connection it opens is set to `PRAGMA query_only = ON`: a write fails in SQLite itself, whatever code tried it. The
reconciliation is read through `store.current`, which works today's result out again without writing; its `run`, which
writes, is out of reach (a test reads this module's imports). Nothing here sends mail or reaches the model.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any

from sqlalchemy import Engine, create_engine, event, func, select
from sqlalchemy.orm import Session

from po_dashboard.assistant.backend import (
    AlertRow,
    CustomerOrder,
    CustomerOrderLine,
    EntryRow,
    ExceptionLevel,
    ExceptionRow,
    InvoiceDifferenceRow,
    LineRow,
    Names,
    OpenItemRow,
    PerformanceRow,
    PoStatus,
    Show,
    Upload,
    Uploads,
)
from po_dashboard.customers import listing
from po_dashboard.customers.keys import name_key, po_key
from po_dashboard.db.alerts import URGENCY, Alert
from po_dashboard.db.customers import Customer, SalesImport, SalesInvoice
from po_dashboard.db.ledger import (
    Acknowledgement,
    Invoice,
    POLine,
    PromisedDateHistory,
    PurchaseOrder,
    Shipment,
    Vendor,
)
from po_dashboard.db.mail import SourceDocument, SourceMessage
from po_dashboard.extraction.scoring import norm_id
from po_dashboard.ledger import performance, reports, thresholds
from po_dashboard.ledger.drafts import invoice_differences
from po_dashboard.ledger.expected import line_expectations
from po_dashboard.ledger.status import line_states
from po_dashboard.quickbooks.reconciliation import views
from po_dashboard.quickbooks.reconciliation.engine import Result
from po_dashboard.quickbooks.reconciliation.store import current


def _local(value: datetime | None) -> date | None:
    """A stored UTC moment as the office's local day."""
    return value.astimezone().date() if value is not None else None


def _refuse_writes(dbapi_connection: Any, _record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA query_only = ON")
    cursor.execute("PRAGMA busy_timeout = 5000")
    cursor.close()


def read_only_engine(engine: Engine) -> Engine:
    """A second engine on the same database file whose every connection refuses to write (PRAGMA query_only)."""
    database = engine.url.database
    if engine.url.get_backend_name() != "sqlite" or not database or database == ":memory:":
        raise ValueError("the live adapter reads the app's SQLite database file")
    reader = create_engine(engine.url, hide_parameters=True)  # no values in an error's text (DEC-13)
    event.listen(reader, "connect", _refuse_writes)
    return reader


class LiveBackend:
    """The records as the pages show them today. Reads only: its engine cannot write."""

    def __init__(self, engine: Engine, today: Callable[[], date] = date.today) -> None:
        self.engine = read_only_engine(engine)
        self._today = today

    def close(self) -> None:
        self.engine.dispose()

    @contextmanager
    def _db(self) -> Iterator[Session]:
        with Session(self.engine) as db:
            yield db

    # --- the read interface --------------------------------------------------------------------------------------

    def as_of(self) -> date:
        return self._today()

    def names(self) -> Names:
        with self._db() as db:
            vendors = tuple(db.scalars(select(Vendor.name).order_by(func.lower(Vendor.name))))
            customers = tuple(db.scalars(select(Customer.name).order_by(Customer.name_key)))
        return Names(vendors=vendors, customers=customers)

    def po_status(self, po_number: str) -> PoStatus | None:
        today = self._today()
        with self._db() as db:
            po = db.scalar(
                select(PurchaseOrder).where(func.lower(PurchaseOrder.po_number) == po_number.strip().lower())
            )
            if po is None:  # "PO 8100" asked of a PO numbered 8100 (DEF-037): the same leading-PO rule as the matcher
                wanted = norm_id(po_number)
                same = [p for p in db.scalars(select(PurchaseOrder)) if wanted and norm_id(p.po_number) == wanted]
                po = same[0] if len(same) == 1 else None
            if po is None:
                return None
            vendor = db.get(Vendor, po.vendor_id)
            if vendor is None:  # a PO's vendor is kept by a foreign key; this only satisfies the type checker
                return None
            chosen = thresholds.load(db)
            states = line_states(db, po.id)
            expected = line_expectations(db, today, po_id=po.id, states=states, chosen=chosen)
            waiting = {
                item.line_id: item.no_ack
                for item in reports.open_items(db, today, vendor_id=po.vendor_id, chosen=chosen)
                if item.po_id == po.id
            }
            history = _promised(db, po.id)
            lines = []
            for line in db.scalars(select(POLine).where(POLine.po_id == po.id).order_by(POLine.line_no)):
                state, expect = states[line.id], expected[line.id]
                lines.append(LineRow(
                    line_no=line.line_no, item=line.item, description=line.description or "", unit=line.unit,
                    ordered=line.ordered_qty, open_qty=state.open_qty, status=state.status.value,
                    promised_history=tuple(history.get(line.id, ())), eta=expect.eta, days_late=expect.days_late,
                    no_ack=waiting.get(line.id, False), needs_update=state.po_needs_update,
                    confirmed=state.facts.confirmed,
                ))  # fmt: skip
            if not lines:
                return None  # a PO with no lines yet has nothing to say; the page shows it as empty
            differences = tuple(
                InvoiceDifferenceRow(invoice=d.invoice, line_no=d.line_no, item=d.item, unit=d.unit,
                                     kind=d.kind, invoiced=d.invoiced, on_po=d.on_po)  # type: ignore[arg-type]
                for d in invoice_differences(db, po.id)
            )  # fmt: skip
            return PoStatus(po_number=po.po_number, vendor=vendor.name, vendor_contact=vendor.contact_email,
                            vendor_contact_name=vendor.contact_name, date_sent=po.date_sent, lines=tuple(lines),
                            entries=tuple(_entries(db, po.id)), invoice_differences=differences)  # fmt: skip

    def open_items(self, show: Show = "all", vendor: str | None = None) -> list[OpenItemRow]:
        today = self._today()
        with self._db() as db:
            vendor_id = None
            if vendor is not None:
                vendor_id = _vendor_id(db, vendor)
                if vendor_id is None:
                    return []
            items = reports.open_items(db, today, show, vendor_id)
            history = _promised(db)
        return [
            OpenItemRow(
                po_number=i.po_number, vendor=i.vendor, line_no=i.line_no, item=i.item, description=i.description,
                unit=i.unit, ordered=i.ordered, open_qty=i.open_qty, status=i.status,  # type: ignore[arg-type]
                promised_history=tuple(history.get(i.line_id, ())), eta=i.expectation.eta,
                days_late=i.expectation.days_late, no_ack=i.no_ack, needs_update=i.needs_update, confirmed=i.confirmed,
            )  # fmt: skip
            for i in items
        ]

    def customer_orders(self, number: str | None = None, customer: str | None = None) -> list[CustomerOrder]:
        with self._db() as db:
            result = current(db, self._today())
            invoices = dict(db.execute(select(SalesInvoice.id, SalesInvoice.invoice_number)).all())
            found = []
            for row in views.order_rows(db, result):
                if number is not None and po_key(row.row.number) != po_key(number):
                    continue
                if customer is not None and name_key(row.row.customer.name) != name_key(customer):
                    continue
                matched = row.reconciled.invoice_ids if row.reconciled else ()
                order = row.row.order
                found.append(CustomerOrder(
                    number=row.row.number, customer=row.row.customer.name,
                    customer_contact=row.row.customer.contact_email, revision=order.revision,
                    pending_revision=row.row.pending is not None, po_date=order.po_date, currency=order.currency,
                    total=row.row.total, invoiced=row.invoiced, remaining=row.remaining, status=row.status,
                    invoices=tuple(dict.fromkeys(invoices[i] for i in matched if i in invoices)),
                    lines=tuple(
                        CustomerOrderLine(line_no=ln.line_no, item=ln.item, qty=ln.qty, unit_price=ln.unit_price)
                        for ln in listing.lines_of(db, order)
                    ),
                ))  # fmt: skip
        return found

    def exceptions(
        self, level: ExceptionLevel | None = None, customer: str | None = None, customer_po: str | None = None
    ) -> list[ExceptionRow]:
        with self._db() as db:
            result: Result = current(db, self._today())
            rows = []
            for q in views.queue(db, result):
                row = ExceptionRow(
                    code=q.problem.code, level=q.problem.level,  # type: ignore[arg-type]
                    message=q.problem.message, customer=q.customer.name if q.customer else None,
                    customer_po=q.number, invoice=q.invoice.invoice_number if q.invoice else None,
                    amount=q.problem.amount,
                    day=q.day,
                )  # fmt: skip
                if level is not None and row.level != level:
                    continue
                if customer is not None and (row.customer is None or name_key(row.customer) != name_key(customer)):
                    continue
                wanted = po_key(customer_po) if customer_po is not None else None
                if wanted is not None and (row.customer_po is None or po_key(row.customer_po) != wanted):
                    continue
                rows.append(row)
        return rows

    def uploads(self) -> Uploads:
        with self._db() as db:
            rows = db.scalars(select(SalesImport).order_by(SalesImport.created_at.desc(), SalesImport.id.desc()))
            return Uploads(uploads=tuple(
                Upload(file_name=u.file_name, uploaded=_local(u.created_at) or self._today(),
                       period_from=u.period_from, period_to=u.period_to)
                for u in rows
            ))  # fmt: skip

    def vendor_performance(self, vendor: str | None = None) -> list[PerformanceRow]:
        with self._db() as db:
            vendor_id = None
            if vendor is not None:
                vendor_id = _vendor_id(db, vendor)
                if vendor_id is None:
                    return []
            return [PerformanceRow.of(p) for p in performance.performance(db, self._today(), vendor_id)]

    def alerts(self, vendor: str | None = None) -> list[AlertRow]:
        with self._db() as db:
            query = (
                select(Alert, PurchaseOrder.po_number, Vendor.name, POLine.line_no)
                .join(PurchaseOrder, PurchaseOrder.id == Alert.po_id)
                .join(Vendor, Vendor.id == PurchaseOrder.vendor_id)
                .outerjoin(POLine, POLine.id == Alert.po_line_id)
                .where(Alert.state != "cleared")
            )
            if vendor is not None:
                vendor_id = _vendor_id(db, vendor)
                if vendor_id is None:
                    return []
                query = query.where(PurchaseOrder.vendor_id == vendor_id)
            found = sorted(db.execute(query).all(), key=lambda r: (URGENCY[r[0].rule], r[0].first_seen, r[0].id))
            return [
                AlertRow(rule=a.rule, state=a.state, po_number=number, vendor=name,  # type: ignore[arg-type]
                         line_no=line_no, since=_local(a.first_seen) or self._today(), quiet_until=a.quiet_until)
                for a, number, name, line_no in found
            ]  # fmt: skip


# ---------------------------------------------------------------------------------------------------------------------


def _vendor_id(db: Session, name: str) -> int | None:
    """A vendor found by its name as the app compares names: case and runs of spaces ignored, never a near match."""
    wanted = name_key(name)
    return next((vid for vid, vname in db.execute(select(Vendor.id, Vendor.name)) if name_key(vname) == wanted), None)


def _promised(db: Session, po_id: int | None = None) -> dict[int, list[date]]:
    """Every promised date of each line, in the order the vendor gave them."""
    query = select(PromisedDateHistory.po_line_id, PromisedDateHistory.promised_date).order_by(
        PromisedDateHistory.recorded_at, PromisedDateHistory.id
    )
    if po_id is not None:
        query = query.join(POLine, POLine.id == PromisedDateHistory.po_line_id).where(POLine.po_id == po_id)
    found: dict[int, list[date]] = defaultdict(list)
    for line_id, promised in db.execute(query):
        found[line_id].append(promised)
    return found


def _entries(db: Session, po_id: int) -> list[EntryRow]:
    """The PO's accepted acknowledgements, shipments and invoices, oldest first, each with the email it came from."""
    made: list[tuple[datetime, int, str, str, int | None]] = []  # (accepted, id, kind, label, document)
    for ack in db.scalars(select(Acknowledgement).where(Acknowledgement.po_id == po_id)):
        made.append((ack.accepted_at, ack.id, "acknowledgement", "Acknowledgement", ack.source_document_id))
    for ship in db.scalars(select(Shipment).where(Shipment.po_id == po_id)):
        made.append((ship.accepted_at, ship.id, "shipment", "Shipment", ship.source_document_id))
    for bill in db.scalars(select(Invoice).where(Invoice.po_id == po_id)):
        made.append((bill.accepted_at, bill.id, "invoice", f"Invoice {bill.invoice_number}", bill.source_document_id))
    documents = [m[4] for m in made if m[4] is not None]
    emails: dict[int, tuple[int, datetime]] = {
        doc_id: (message_id, received)
        for doc_id, message_id, received in db.execute(
            select(SourceDocument.id, SourceMessage.id, SourceMessage.received_at)
            .join(SourceMessage, SourceMessage.id == SourceDocument.message_id)
            .where(SourceDocument.id.in_(documents or [0]))
        )
    }
    rows = []
    for accepted, _, kind, label, document in sorted(made, key=lambda m: (m[0], m[1])):
        email = emails.get(document) if document is not None else None
        rows.append(EntryRow(
            kind=kind, label=label, accepted=_local(accepted) or date.min,  # type: ignore[arg-type]
            email_id=email[0] if email else None, email_received=_local(email[1]) if email else None,
        ))  # fmt: skip
    return rows
