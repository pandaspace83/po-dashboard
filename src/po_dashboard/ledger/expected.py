"""When a line is expected, and whether it is late (DEC-39 items 3 and 5). Computed from accepted facts, never stored.

The promised date is the vendor's, from an acknowledgement. Once a shipment carries an arrival estimate, that estimate
is the better guide and takes over, because it can move the date earlier or later. Both are kept so the page can show
each. A line that is closed, or has nothing open, is never late. The requested date is never used (DEC-75 (8)).

This is the one late test: Open items, the PO pages and the alert rules all read `line_expectations`, which applies the
grace from the settings, so a line is Late on a page at the same moment its alert is raised (DEC-75 (8)).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.db.ledger import POLine, PromisedDateHistory, Shipment, ShipmentLine
from po_dashboard.ledger import thresholds
from po_dashboard.ledger.status import LineState, line_states

Source = Literal["shipment", "promised"]


@dataclass(frozen=True)
class Grace:
    """Calendar days a line may run past its date before it counts as late, by where the date came from."""

    promised: int = 0
    shipment: int = 0

    @classmethod
    def from_thresholds(cls, chosen: thresholds.Thresholds) -> Grace:
        return cls(promised=chosen.overdue_grace_days, shipment=chosen.shipment_grace_days)


NO_GRACE = Grace()


@dataclass(frozen=True)
class Expectation:
    promised: date | None  # the vendor's latest promised date
    eta: date | None  # the latest shipment estimate for the line
    expected: date | None  # the date to plan on: the estimate if there is one, else the promised date
    source: Source | None
    days_late: int  # whole days past `expected` once the line is late (past its grace); zero otherwise

    @property
    def late(self) -> bool:
        return self.days_late > 0


def expectation(
    promised: date | None, eta: date | None, today: date, closed: bool = False, grace: Grace = NO_GRACE
) -> Expectation:
    """`grace` is given by `line_expectations` from the settings; with none, a line is late the day after its date.
    Once late, the days late count from the date itself, not from the end of the grace."""
    expected: date | None = None
    source: Source | None = None
    allowed = 0
    if eta:
        expected, source, allowed = eta, "shipment", grace.shipment
    elif promised:
        expected, source, allowed = promised, "promised", grace.promised
    past = 0 if closed or expected is None else (today - expected).days
    late = past if past > max(allowed, 0) else 0
    return Expectation(promised=promised, eta=eta, expected=expected, source=source, days_late=late)


def line_expectations(
    db: Session,
    today: date,
    po_id: int | None = None,
    states: dict[int, LineState] | None = None,
    chosen: thresholds.Thresholds | None = None,
) -> dict[int, Expectation]:
    """The expectation of every line, or of one PO's lines, keyed by line id, with the grace in force."""
    grace = Grace.from_thresholds(thresholds.load(db) if chosen is None else chosen)
    promised_query = select(PromisedDateHistory.po_line_id, PromisedDateHistory.promised_date).order_by(
        PromisedDateHistory.recorded_at, PromisedDateHistory.id
    )
    eta_query = (
        select(ShipmentLine.po_line_id, ShipmentLine.eta, Shipment.eta)
        .join(Shipment, Shipment.id == ShipmentLine.shipment_id)
        .order_by(Shipment.accepted_at, Shipment.id)
    )
    if po_id is not None:
        promised_query = promised_query.join(POLine, POLine.id == PromisedDateHistory.po_line_id).where(
            POLine.po_id == po_id
        )
        eta_query = eta_query.where(Shipment.po_id == po_id)
    promised = {line_id: day for line_id, day in db.execute(promised_query)}  # the last row for a line wins
    etas: dict[int, date] = {}
    for line_id, own, shared in db.execute(eta_query):
        estimate = own or shared
        if estimate:
            etas[line_id] = estimate
    states = line_states(db, po_id) if states is None else states
    return {
        line_id: expectation(promised.get(line_id), etas.get(line_id), today, state.status.done, grace)
        for line_id, state in states.items()
    }
