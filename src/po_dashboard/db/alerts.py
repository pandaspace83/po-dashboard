"""Stored alerts (ARCHITECTURE §8, DEC-75): one row for each (line or PO, rule), written by the rules engine.

An alert is derived from the ledger, so it never blocks a ledger change: it goes with its PO or line. A row is kept
when its condition clears (state `cleared`) and is opened again, as new, if the condition returns. Contacted, Snooze
and Dismiss (PD-5.2) act on the row; the engine brings it back when its date passes or when `basis`, the fact the
alert rests on, changes (DEC-75 (9)).
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from po_dashboard.db.base import Base, UTCDateTime, utcnow

RULES = ("no_ack", "overdue", "date_slip", "unconfirmed_balance", "shipment_late", "due_soon")  # DEC-75 (2)
PER_PO = ("no_ack",)  # one alert for the whole PO; every other rule has one per line
STATES = ("open", "contacted", "snoozed", "dismissed", "cleared")
QUIET = ("contacted", "snoozed")  # states that last until a date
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


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} in ({', '.join(repr(value) for value in values)})"


class Alert(Base):
    __tablename__ = "alert"
    __table_args__ = (
        CheckConstraint(_one_of("rule", RULES), name="rule_known"),
        CheckConstraint(_one_of("state", STATES), name="state_known"),
        CheckConstraint(f"({_one_of('rule', PER_PO)}) = (po_line_id is null)", name="per_po_or_per_line"),
        CheckConstraint(f"({_one_of('state', QUIET)}) = (quiet_until is not null)", name="quiet_has_a_date"),
        CheckConstraint("(state = 'cleared') = (cleared_at is not null)", name="cleared_has_a_time"),
        UniqueConstraint("rule", "po_line_id", name="uq_alert_rule_po_line_id"),
        # A PO-wide alert has no line, and SQLite counts every empty value as different: this index keeps it single.
        Index("uq_alert_rule_po_id_whole_po", "rule", "po_id", unique=True, sqlite_where=text("po_line_id is null")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    rule: Mapped[str] = mapped_column(String(24))
    po_id: Mapped[int] = mapped_column(ForeignKey("purchase_order.id", ondelete="CASCADE"), index=True)
    po_line_id: Mapped[int | None] = mapped_column(ForeignKey("po_line.id", ondelete="CASCADE"), index=True)
    state: Mapped[str] = mapped_column(String(16), default="open")
    basis: Mapped[str] = mapped_column(String(200))  # the fact it rests on: a date, or a quantity and "no date"
    note: Mapped[str | None] = mapped_column(String(500), default=None)  # what the buyer wrote on Contacted
    quiet_until: Mapped[date | None] = mapped_column(Date, default=None)  # contacted or snoozed until this day
    first_seen: Mapped[datetime] = mapped_column(UTCDateTime)  # when this occurrence was raised
    last_changed: Mapped[datetime] = mapped_column(UTCDateTime)
    cleared_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    version: Mapped[int] = mapped_column(Integer, server_default="1")  # a stale form is refused (DEC-52)

    __mapper_args__ = {"version_id_col": version}
