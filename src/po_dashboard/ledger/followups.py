"""The Follow-ups queue and what a person does with an alert (REQ-FU-02, DEC-75 (3), (6) and (9)).

Contacted needs a note and keeps the alert quiet for the contacted-quiet business days; Snooze is until a day the person
picks; Dismiss lasts until what the alert rests on changes. The rules engine brings an alert back on its day or when
its basis changes (`rules/alerts.py`). Every action is audited with the person's name and holds no document text.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Final

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from po_dashboard.auth.service import audit
from po_dashboard.db.alerts import RULES, Alert
from po_dashboard.db.ledger import POLine, PurchaseOrder, Vendor
from po_dashboard.db.models import AppUser
from po_dashboard.ledger import thresholds
from po_dashboard.ledger.errors import LedgerError
from po_dashboard.ledger.reports import OpenItem, open_items

MAX_NOTE = 500
MAX_SNOOZE_DAYS = 365
ACTIONS: Final = ("contacted", "snooze", "dismiss", "reopen")
VIEWS: Final = ("open", "quiet", "dismissed")  # the tabs: open; contacted and snoozed; dismissed
STATES_IN = {"open": ("open",), "quiet": ("contacted", "snoozed"), "dismissed": ("dismissed",)}

TITLES = {
    "no_ack": "No acknowledgement",
    "overdue": "Overdue",
    "shipment_late": "Shipment late",
    "date_slip": "Promised date slipped",
    "unconfirmed_balance": "Quantity or date not confirmed",
    "due_soon": "Due soon",
}
URGENCY = {rule: rank for rank, rule in enumerate(
    ("overdue", "shipment_late", "no_ack", "unconfirmed_balance", "date_slip", "due_soon"))}  # fmt: skip
if not set(TITLES) == set(RULES) == set(URGENCY):
    raise RuntimeError("every alert rule needs a title and an urgency")


@dataclass(frozen=True)
class QueueRow:
    alert: Alert
    po_number: str
    vendor: str
    line_no: int | None
    item: str
    draft_line: int | None  # the line a drafted message is for (DEC-75 (7)); None when no open line has one

    @property
    def title(self) -> str:
        return TITLES[self.alert.rule]


def add_business_days(start: date, count: int) -> date:
    """`count` weekdays after `start` (weekends only, DEC-42)."""
    day = start
    while count > 0:
        day += timedelta(days=1)
        count -= day.weekday() < 5
    return day


def counts(db: Session) -> dict[str, int]:
    """How many alerts each tab holds."""
    found = {view: 0 for view in VIEWS}
    for state in db.scalars(select(Alert.state).where(Alert.state != "cleared")):
        for view, states in STATES_IN.items():
            if state in states:
                found[view] += 1
    return found


def open_by_rule(db: Session) -> list[tuple[str, int]]:
    """The open alerts counted by rule, most urgent rule first: Home's strip. Rules with none are left out."""
    found: dict[str, int] = {}
    for rule in db.scalars(select(Alert.rule).where(Alert.state == "open")):
        found[rule] = found.get(rule, 0) + 1
    return [(TITLES[rule], found[rule]) for rule in sorted(found, key=URGENCY.__getitem__)]


def queue(db: Session, view: str, today: date) -> list[QueueRow]:
    """The alerts in a tab, most urgent first, then the oldest."""
    states = STATES_IN.get(view, STATES_IN["open"])
    rows = db.execute(
        select(Alert, PurchaseOrder.po_number, Vendor.name, POLine.line_no, POLine.item)
        .join(PurchaseOrder, PurchaseOrder.id == Alert.po_id)
        .join(Vendor, Vendor.id == PurchaseOrder.vendor_id)
        .outerjoin(POLine, POLine.id == Alert.po_line_id)
        .where(Alert.state.in_(states))
    ).all()
    waiting: dict[int, int] = {}  # the first line of a PO still waiting for an acknowledgement
    if any(alert.rule == "no_ack" for alert, *_ in rows):
        for item in open_items(db, today):
            if item.no_ack:
                waiting.setdefault(item.po_id, item.line_no)
    found = [
        QueueRow(alert, po, vendor, line_no, item or "", line_no if line_no is not None else waiting.get(alert.po_id))
        for alert, po, vendor, line_no, item in rows
    ]
    found.sort(key=lambda r: (URGENCY[r.alert.rule], r.alert.first_seen, r.alert.id))
    return found


def _fail(message: str) -> LedgerError:
    return LedgerError(message)


def act(
    db: Session, alert_id: int, seen: int, action: str, actor: AppUser, today: date, note: str = "",
    until: date | None = None, client_address: str | None = None,
) -> None:  # fmt: skip
    """Contacted, Snooze, Dismiss or Reopen one alert. The caller commits; a stale or impossible request is refused."""
    if action not in ACTIONS:
        raise _fail("That action is not known.")
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise _fail("That alert was not found.")
    if alert.version != seen:
        raise _fail("This alert was changed by someone else or by the hourly check. Reload the page.")
    if alert.state == "cleared":
        raise _fail("This alert has cleared by itself; nothing more to do.")
    before = {"state": alert.state, "quiet_until": alert.quiet_until.isoformat() if alert.quiet_until else None}
    note = " ".join(note.split())
    if action == "contacted":
        if not note:
            raise _fail("Write a note about the contact (who you spoke to, what they said).")
        if len(note) > MAX_NOTE:
            raise _fail(f"Keep the note to {MAX_NOTE} characters.")
        quiet = thresholds.load(db).contacted_quiet_business_days
        alert.state, alert.quiet_until, alert.note = "contacted", add_business_days(today, quiet), note
    elif action == "snooze":
        if until is None or until <= today:
            raise _fail("Pick a day after today.")
        if until > today + timedelta(days=MAX_SNOOZE_DAYS):
            raise _fail("Pick a day within a year.")
        alert.state, alert.quiet_until = "snoozed", until
        alert.note = note[:MAX_NOTE] or alert.note
    elif action == "dismiss":
        alert.state, alert.quiet_until = "dismissed", None
        alert.note = note[:MAX_NOTE] or alert.note
    else:  # reopen
        if alert.state == "open":
            raise _fail("This alert is already open.")
        alert.state, alert.quiet_until = "open", None
    try:
        db.flush()
    except (StaleDataError, IntegrityError):
        db.rollback()
        raise _fail("This alert was changed by someone else or by the hourly check. Reload the page.") from None
    after = {"state": alert.state, "quiet_until": alert.quiet_until.isoformat() if alert.quiet_until else None}
    if action in ("contacted", "snooze", "dismiss") and note:
        after["note"] = note
    audit(db, f"alert.{action}", actor, f"alert:{alert.id}", client_address, before=before, after=after)


def item_line(item: OpenItem) -> str:  # a short line for a screen reader or a log; no document text
    return f"{item.po_number} line {item.line_no}"
