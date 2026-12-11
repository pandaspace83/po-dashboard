"""The reminder to upload the QuickBooks Open POs report again (owner, 2026-12-11): one sentence on every page, kept for
a minute so a page costs no extra query most of the time. It never stops a page from showing."""

from __future__ import annotations

import time

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from po_dashboard.ledger.quickbooks import report_reminder

_SECONDS = 60
_cached: dict[Engine, tuple[float, str | None]] = {}


def forget() -> None:
    _cached.clear()


def reminder(engine: Engine) -> str | None:
    clock = time.monotonic()
    hit = _cached.get(engine)
    if hit is not None and clock - hit[0] < _SECONDS:
        return hit[1]
    try:
        with Session(engine) as db:
            found = report_reminder(db)
    except Exception:
        found = None
    _cached[engine] = (clock, found)
    return found
