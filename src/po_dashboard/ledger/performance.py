"""Vendor performance (OPEN-31, DEC-77 (2)): five measures over all time, from accepted records only. Plain code;
nothing here is stored or changes data, and the assistant only reports what this works out (DEC-64).

- On-time share: of the lines with a first promised date, not cancelled, that are finished or past that date, the share
  finished on or before it. Meeting a slipped date is not on time.
- Average days late: over the late lines, the day finished (today, for a line still open) less the first promised date.
- Business days to acknowledge: for each PO with a date sent and an acknowledgement, the weekdays from the date sent to
  the first acknowledgement (the day its email came in, else the day it was accepted), as DEC-22 counts them.
- Slips per PO: an acknowledgement or entry that moved any of a PO's promised dates later is one slip for that PO.
- Short shipments: lines closed by hand as short, or shipped in full to a confirmed quantity below the ordered one.

Days are calendar days with no grace: on time means by the date itself. A line is finished on the day its shipments and
invoices together reached the status engine's target (the shipped date, else the invoice date, else the day it was
accepted), or on the day a person closed it as received or short. A measure with nothing to count is None, never 0.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.db.ledger import (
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
from po_dashboard.db.mail import SourceDocument, SourceMessage
from po_dashboard.ledger.closing import from_report
from po_dashboard.ledger.reports import business_days_since
from po_dashboard.ledger.status import ZERO, LineState, LineStatus, line_states

TENTH = Decimal("0.1")


def _local(value: datetime | None) -> date | None:
    """A stored UTC moment as the office's local day."""
    return value.astimezone().date() if value is not None else None


def _mean(values: list[int]) -> Decimal | None:
    if not values:
        return None
    return (Decimal(sum(values)) / len(values)).quantize(TENTH, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class VendorPerformance:
    vendor_id: int
    vendor: str
    judged_lines: int = 0  # lines the on-time share is counted over
    on_time_lines: int = 0
    late_days: tuple[int, ...] = ()  # one for each late line
    ack_days: tuple[int, ...] = ()  # one for each acknowledged PO with a date sent
    waiting_pos: int = 0  # sent, not acknowledged, and still open
    promised_pos: int = 0  # POs with at least one promised date
    slips: tuple[int, ...] = ()  # for each of those POs, how many times its promised dates moved later
    finished_lines: int = 0  # lines finished, the base for short shipments
    short_lines: int = 0

    @property
    def on_time_percent(self) -> int | None:
        if not self.judged_lines:
            return None
        return int((Decimal(100 * self.on_time_lines) / self.judged_lines).quantize(Decimal(1), ROUND_HALF_UP))

    @property
    def late_lines(self) -> int:
        return len(self.late_days)

    @property
    def average_days_late(self) -> Decimal | None:
        return _mean(list(self.late_days))

    @property
    def average_ack_days(self) -> Decimal | None:
        return _mean(list(self.ack_days))

    @property
    def slips_per_po(self) -> Decimal | None:
        return _mean(list(self.slips))

    @property
    def most_slips(self) -> int | None:
        return max(self.slips) if self.slips else None

    @property
    def empty(self) -> bool:
        """Nothing to measure yet: no line judged, no PO acknowledged or promised, nothing finished."""
        return not (self.judged_lines or self.ack_days or self.promised_pos or self.finished_lines or self.waiting_pos)


@dataclass
class _Line:
    po_id: int
    ordered: Decimal
    closed_reason: str | None
    closed_at: datetime | None
    by_report: bool = False  # closed because the Open POs report no longer lists it: the arrival day is unknown
    promised: list[tuple[date, int | None, datetime]] = field(default_factory=list)  # (date, ack id, recorded at)
    moves: list[tuple[date, str, Decimal]] = field(default_factory=list)  # (day, "ship" or "bill", quantity)


def finished_on(line: _Line, state: LineState) -> date | None:
    """The day the line was finished, or None while it is not (see the module's note)."""
    if line.closed_reason == "cancelled":
        return None
    target = state.facts.ordered if state.facts.confirmed is None else min(state.facts.confirmed, state.facts.ordered)
    shipped = billed = ZERO
    for day, kind, qty in sorted(line.moves, key=lambda m: m[0]):
        if kind == "ship":
            shipped += qty
        else:
            billed += qty
        if target > 0 and max(shipped, billed) >= target:
            return day
    if line.closed_reason in ("received", "short") and not line.by_report:
        return _local(line.closed_at)
    return None


def _lines(db: Session, vendor_id: int | None) -> tuple[dict[int, _Line], dict[int, tuple[int, date | None]]]:
    """Every line with its promised dates and its shipments and invoices, and every PO's vendor and date sent."""
    pos_query = select(PurchaseOrder.id, PurchaseOrder.vendor_id, PurchaseOrder.date_sent)
    if vendor_id is not None:
        pos_query = pos_query.where(PurchaseOrder.vendor_id == vendor_id)
    pos = {po_id: (vid, sent) for po_id, vid, sent in db.execute(pos_query)}
    lines = {
        line_id: _Line(po_id, ordered, reason, closed_at, from_report(note))
        for line_id, po_id, ordered, reason, closed_at, note in db.execute(
            select(
                POLine.id, POLine.po_id, POLine.ordered_qty, POLine.closed_reason, POLine.closed_at, POLine.close_note
            ).where(POLine.po_id.in_(list(pos) or [0]))
        )
    }
    for line_id, promised, ack_id, recorded in db.execute(
        select(
            PromisedDateHistory.po_line_id, PromisedDateHistory.promised_date, PromisedDateHistory.ack_id,
            PromisedDateHistory.recorded_at,
        ).order_by(PromisedDateHistory.recorded_at, PromisedDateHistory.id)
    ):  # fmt: skip
        if line_id in lines:
            lines[line_id].promised.append((promised, ack_id, recorded))
    for line_id, qty, shipped_at, accepted in db.execute(
        select(ShipmentLine.po_line_id, ShipmentLine.qty, Shipment.shipped_at, Shipment.accepted_at).join(
            Shipment, Shipment.id == ShipmentLine.shipment_id
        )
    ):
        if line_id in lines:
            lines[line_id].moves.append((shipped_at or _local(accepted) or date.min, "ship", qty))
    for line_id, qty, invoice_date, accepted in db.execute(
        select(InvoiceLine.po_line_id, InvoiceLine.qty, Invoice.invoice_date, Invoice.accepted_at).join(
            Invoice, Invoice.id == InvoiceLine.invoice_id
        )
    ):
        if line_id in lines:
            lines[line_id].moves.append((invoice_date or _local(accepted) or date.min, "bill", qty))
    return lines, pos


def _first_acks(db: Session, po_ids: list[int]) -> dict[int, date]:
    """Each PO's first acknowledgement: the day its email came in, else the day a person accepted it."""
    found: dict[int, date] = {}
    rows = db.execute(
        select(Acknowledgement.po_id, Acknowledgement.accepted_at, SourceMessage.received_at)
        .outerjoin(SourceDocument, SourceDocument.id == Acknowledgement.source_document_id)
        .outerjoin(SourceMessage, SourceMessage.id == SourceDocument.message_id)
        .where(Acknowledgement.po_id.in_(po_ids or [0]))
        .order_by(Acknowledgement.accepted_at, Acknowledgement.id)
    )
    for po_id, accepted, received in rows:
        day = _local(received) or _local(accepted)
        if day is not None and (po_id not in found or day < found[po_id]):
            found[po_id] = day
    return found


@dataclass
class _Tally:
    judged: int = 0
    on_time: int = 0
    late: list[int] = field(default_factory=list)
    finished: int = 0
    short: int = 0
    ack: list[int] = field(default_factory=list)
    waiting: int = 0
    slips: list[int] = field(default_factory=list)


def performance(db: Session, today: date, vendor_id: int | None = None) -> list[VendorPerformance]:
    """The five measures for every vendor, or for one. A vendor with no POs is listed with nothing counted."""
    vendors_query = select(Vendor.id, Vendor.name)
    if vendor_id is not None:
        vendors_query = vendors_query.where(Vendor.id == vendor_id)
    vendors = dict(db.execute(vendors_query).all())
    lines, pos = _lines(db, vendor_id)
    states = line_states(db)
    acks = _first_acks(db, list(pos))
    tally: dict[int, _Tally] = defaultdict(_Tally)
    open_pos: set[int] = set()
    slips: dict[int, set[object]] = defaultdict(set)  # PO id -> the acknowledgements or entries that moved a date later
    promised_pos: set[int] = set()
    for line_id, line in lines.items():
        state = states[line_id]
        t = tally[pos[line.po_id][0]]
        if not state.status.done:
            open_pos.add(line.po_id)
        previous: date | None = None
        for promised, ack_id, recorded in line.promised:
            promised_pos.add(line.po_id)
            if previous is not None and promised > previous:
                slips[line.po_id].add(ack_id if ack_id is not None else ("by hand", recorded))
            previous = promised
        if line.closed_reason == "cancelled":
            continue
        done = finished_on(line, state)
        if done is None and line.by_report:
            continue  # not judged: when it arrived is unknown
        if done is not None:
            t.finished += 1
            moved = max(state.facts.shipped, state.facts.invoiced)
            t.short += line.closed_reason == "short" or (state.status is LineStatus.SHIPPED and moved < line.ordered)
        first = line.promised[0][0] if line.promised else None
        if first is None or (done is None and first >= today):
            continue  # nothing promised, or not due yet: not judged
        t.judged += 1
        if done is not None and done <= first:
            t.on_time += 1
        else:
            t.late.append(((done or today) - first).days)
    for po_id, (vid, sent) in pos.items():
        if sent is None:
            continue
        if po_id in acks:
            tally[vid].ack.append(business_days_since(sent, acks[po_id]))
        elif po_id in open_pos:
            tally[vid].waiting += 1
    for po_id in promised_pos:
        tally[pos[po_id][0]].slips.append(len(slips.get(po_id, ())))
    out = []
    for vid, name in vendors.items():
        t = tally[vid]
        out.append(VendorPerformance(
            vendor_id=vid, vendor=name, judged_lines=t.judged, on_time_lines=t.on_time, late_days=tuple(t.late),
            ack_days=tuple(t.ack), waiting_pos=t.waiting, promised_pos=len(t.slips), slips=tuple(t.slips),
            finished_lines=t.finished, short_lines=t.short,
        ))  # fmt: skip
    return sorted(out, key=lambda p: p.vendor.lower())


def _n(count: int, one: str, many: str | None = None) -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


def words(p: VendorPerformance) -> list[tuple[str, str]]:
    """Each measure as a label and its value in words, for the vendor page and the assistant. A measure with nothing
    to count says so."""
    none = "nothing to count yet"
    out = []
    if p.on_time_percent is None:
        out.append(("On time", none))
    else:
        out.append(("On time", f"{p.on_time_percent}% ({p.on_time_lines} of {_n(p.judged_lines, 'line')} finished by "
                               "the first promised date)"))  # fmt: skip
    if p.average_days_late is None:
        out.append(("Days late", "no late lines" if p.judged_lines else none))
    else:
        out.append(("Days late", f"{p.average_days_late} on average, over {_n(p.late_lines, 'late line')}"))
    if p.average_ack_days is None:
        ack = none
    else:
        ack = f"{p.average_ack_days} business days on average, over {_n(len(p.ack_days), 'PO')}"
    if p.waiting_pos:
        ack += f"; {_n(p.waiting_pos, 'PO')} still waiting"
    out.append(("To acknowledge", ack))
    if p.slips_per_po is None:
        out.append(("Slips per PO", none))
    else:
        out.append(("Slips per PO", f"{p.slips_per_po} on average over {_n(p.promised_pos, 'PO')} with a promised "
                                    f"date; at most {p.most_slips} on one PO"))  # fmt: skip
    if not p.finished_lines:
        out.append(("Short shipments", none))
    else:
        out.append(("Short shipments", f"{p.short_lines} of {_n(p.finished_lines, 'finished line')}"))
    return out
