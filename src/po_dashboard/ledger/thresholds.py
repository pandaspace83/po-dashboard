"""The follow-up thresholds (DEC-22, DEC-75 (4) and (8)): their defaults, and reading them from the `setting` table.

A row in the table wins. With no row, or a value that is not a whole number from 0 to 365, the default applies, so a
damaged setting can never stop the Open items page or the alerts. The admin Settings page (PD-5.1b) writes the rows.
Read with plain SQL so purchasing code stays apart from the customer side (DEC-56).
"""

from __future__ import annotations

from dataclasses import dataclass, fields

from sqlalchemy import text as sql
from sqlalchemy.orm import Session

PREFIX = "alerts."  # each threshold is the row `alerts.<field name>`
LARGEST = 365  # anything above a year is a typing mistake, not a threshold


@dataclass(frozen=True)
class Thresholds:
    """Days. The defaults are DEC-22's; the owner will settle them on the Settings page."""

    no_ack_business_days: int = 2  # a sent PO with no acknowledgement for more than this many business days
    overdue_grace_days: int = 1  # a line is late once more than this many days have passed since its promised date
    shipment_grace_days: int = 2  # ... or since its latest shipment estimate (calendar days, DEC-75 (8))
    due_soon_days: int = 3  # a nudge when the promised date is this close and nothing has shipped
    contacted_quiet_business_days: int = 5  # Contacted keeps an alert quiet this long (DEC-75 (3))


DEFAULTS = Thresholds()
NAMES = tuple(field.name for field in fields(Thresholds))


def key(name: str) -> str:
    return PREFIX + name


def whole(raw: object) -> int | None:
    text = str(raw).strip()
    if not text.isascii() or not text.isdigit():
        return None
    value = int(text)
    return value if value <= LARGEST else None


def load(db: Session) -> Thresholds:
    """The thresholds in force: each row that holds a usable value, else the default."""
    found = db.execute(sql("select key, value from setting where key like :prefix"), {"prefix": PREFIX + "%"})
    rows: dict[str, object] = {str(name): value for name, value in found}
    chosen: dict[str, int] = {}
    for name in NAMES:
        value = whole(rows[key(name)]) if key(name) in rows else None
        if value is not None:
            chosen[name] = value
    return Thresholds(**chosen)
