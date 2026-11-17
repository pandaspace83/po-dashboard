"""The rules engine (ARCHITECTURE §8, DEC-75): the six vendor follow-up rules, kept as stored alerts. Plain code only.

Every condition is read from the Open items list (`ledger/reports.open_items`), the same list the page shows, so an
alert and the page cannot disagree (DEC-75 (1)):

- `no_ack`: a line of a sent PO has had no acknowledgement for more than N business days. One alert per PO.
- `overdue`: the line is late against its promised date (no shipment estimate yet), past its grace.
- `shipment_late`: the line is late against its latest shipment estimate, past its grace.
- `date_slip`: an accepted acknowledgement moved the promised date later.
- `unconfirmed_balance`: the vendor confirmed a different quantity (the original PO needs updating), or acknowledged
  with no date.
- `due_soon`: nothing has shipped and the promised date is within N days.

Each alert keeps `basis`, the fact it rests on. A contacted or snoozed alert comes back on its `quiet_until` day; a
contacted, snoozed or dismissed alert comes back at once if its basis changes (DEC-75 (9)). An alert whose condition
has gone is cleared, and opened again as new if the condition returns. The engine writes no audit rows; it runs after
each accepted document or entry by hand and once an hour (`scheduler/loop.run_rules`).
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from po_dashboard.db.alerts import Alert
from po_dashboard.db.base import utcnow
from po_dashboard.ledger.reports import OpenItem, open_items

log = logging.getLogger("po_dashboard.rules")

Key = tuple[str, int, int | None]  # (rule, PO id, line id); the line is None for a rule kept per PO


@dataclass(frozen=True)
class Outcome:
    raised: int = 0  # new alerts, and cleared ones whose condition came back
    reopened: int = 0  # contacted, snoozed or dismissed alerts back in the queue
    cleared: int = 0
    open: int = 0  # alerts open after the run

    @property
    def changed(self) -> bool:
        return bool(self.raised or self.reopened or self.cleared)


def _day(value: date | None) -> str:
    return value.isoformat() if value is not None else ""


def _quantity(value: Decimal) -> str:
    return format(value.normalize(), "f")


def conditions(items: Iterable[OpenItem]) -> dict[Key, str]:
    """Every alert the open lines call for, with the fact each one rests on."""
    found: dict[Key, str] = {}
    for item in items:
        expected = item.expectation
        if expected.late:
            rule = "shipment_late" if expected.source == "shipment" else "overdue"
            found[(rule, item.po_id, item.line_id)] = _day(expected.expected)
        if item.slipped:
            found[("date_slip", item.po_id, item.line_id)] = _day(expected.promised)
        unconfirmed = []
        if item.needs_update and item.confirmed is not None:
            unconfirmed.append(f"confirmed {_quantity(item.confirmed)} of {_quantity(item.ordered)}")
        if item.no_date:
            unconfirmed.append("no date")
        if unconfirmed:
            found[("unconfirmed_balance", item.po_id, item.line_id)] = "; ".join(unconfirmed)
        if item.due_soon:
            found[("due_soon", item.po_id, item.line_id)] = _day(expected.promised)
        if item.no_ack:
            found[("no_ack", item.po_id, None)] = _day(item.date_sent)
    return found


def _change(row: Alert, now: datetime, **values: Any) -> None:
    for name, value in values.items():
        setattr(row, name, value)
    row.last_changed = now


def refresh(db: Session, today: date | None = None, now: datetime | None = None) -> Outcome:
    """Bring the stored alerts in line with the ledger on `today` (the office's local date). The caller commits."""
    today = date.today() if today is None else today
    now = utcnow() if now is None else now
    wanted = conditions(open_items(db, today))
    rows: dict[Key, Alert] = {(row.rule, row.po_id, row.po_line_id): row for row in db.scalars(select(Alert))}
    raised = reopened = cleared = 0
    for key, basis in wanted.items():
        row = rows.get(key)
        if row is None:
            rule, po_id, line_id = key
            db.add(Alert(rule=rule, po_id=po_id, po_line_id=line_id, state="open", basis=basis, first_seen=now,
                         last_changed=now))  # fmt: skip
            raised += 1
        elif row.state == "cleared":
            _change(row, now, state="open", basis=basis, first_seen=now, cleared_at=None)
            raised += 1
        elif row.basis != basis:  # what it rests on changed: back in the queue, whatever a person did (DEC-75 (9))
            reopened += row.state != "open"
            _change(row, now, state="open", basis=basis, quiet_until=None)
        elif row.quiet_until is not None and today >= row.quiet_until:
            _change(row, now, state="open", quiet_until=None)
            reopened += 1
    for key, row in rows.items():
        if key not in wanted and row.state != "cleared":
            _change(row, now, state="cleared", quiet_until=None, cleared_at=now)
            cleared += 1
    db.flush()
    still_open = sum(1 for row in db.scalars(select(Alert).where(Alert.state == "open")))
    return Outcome(raised=raised, reopened=reopened, cleared=cleared, open=still_open)


def refresh_in(engine: Engine, today: date | None = None) -> Outcome:
    """One run in a transaction of its own: the hourly clock's work."""
    with Session(engine) as db:
        outcome = refresh(db, today)
        db.commit()
    return outcome


def refresh_quietly(db: Session) -> Outcome | None:
    """After a person's change is committed: bring the alerts up to date in a transaction of its own. A failure is
    logged by type and left to the hourly run, so it can never undo or refuse what the person did."""
    try:
        outcome = refresh(db)
        db.commit()
    except Exception as problem:
        db.rollback()
        log.warning("alert refresh failed: %s", type(problem).__name__)
        return None
    return outcome
