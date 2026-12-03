"""The health banner and the health page (NFR-05, DEC-75 (2)): is mail being read, and what went wrong if not.

`scan_stale` is not a queue item: it is a banner on every page and a strip on Home. It is plain code over the scan
state the scanner keeps, and it shows only fixed reasons (the scanner never stores mail text there).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from po_dashboard.db.base import utcnow
from po_dashboard.db.mail import Extraction, Mailbox, ScanState, SourceDocument
from po_dashboard.intake import worker
from po_dashboard.models import llm

STALE_AFTER = timedelta(minutes=30)  # NFR-05
_CACHE_SECONDS = 20.0


@dataclass(frozen=True)
class MailboxHealth:
    address: str
    state: str  # connected, needs_reconnect, disconnected
    last_success: datetime | None
    error: str | None
    failures: int


def mailboxes(db: Session) -> list[MailboxHealth]:
    """Each mailbox that should be read (not disconnected), with its newest success and any current error."""
    found = []
    for box in db.scalars(select(Mailbox).where(Mailbox.state != "disconnected").order_by(Mailbox.address)):
        scans = list(db.scalars(select(ScanState).where(ScanState.mailbox_id == box.id)))
        successes = [s.last_success for s in scans if s.last_success is not None]
        errors = [s for s in scans if s.last_error]
        found.append(MailboxHealth(
            box.address, box.state, max(successes) if successes else None,
            errors[0].last_error if errors else ("the sign-in lapsed: connect the mailbox again"
                                                  if box.state == "needs_reconnect" else None),
            max((s.failures for s in errors), default=0),
        ))  # fmt: skip
    return found


def problems(db: Session, now: datetime | None = None) -> list[str]:
    """Plain sentences for the banner; empty when mail is being read. No mailbox set up is not a problem here."""
    now = utcnow() if now is None else now
    out = []
    for box in mailboxes(db):
        if box.error:
            out.append(f"{box.address}: {box.error}.")
        elif box.last_success is None:
            out.append(f"{box.address}: no successful scan yet.")
        elif now - box.last_success > STALE_AFTER:
            minutes = int((now - box.last_success).total_seconds() // 60)
            out.append(f"{box.address}: no successful scan for {minutes} minutes.")
    if not worker.sandbox_present():  # DEC-101 (1): no fence, no reading
        waiting = db.scalar(select(func.count()).select_from(SourceDocument).where(SourceDocument.state == "stored"))
        if waiting:
            out.append(f"{waiting} document{'s' if waiting != 1 else ''} waiting: the safe reader is not available.")
    reason = llm.waiting_reason()  # §18.6: the AI provider is not reading (after its retries, or the day's ceiling)
    if reason:
        queued = db.scalar(select(func.count()).select_from(Extraction).where(Extraction.state == "queued"))
        if queued:
            out.append(f"{queued} document{'s' if queued != 1 else ''} waiting: {reason}.")
    return out


_cached: dict[Engine, tuple[float, list[str]]] = {}


def forget() -> None:
    """Drop what the banner remembered (a test, or right after a scan, wants the truth at once)."""
    _cached.clear()


def banner(engine: Engine) -> list[str]:
    """For every page: `problems`, remembered for a few seconds so a page costs no extra query most of the time."""
    key, clock = engine, time.monotonic()
    hit = _cached.get(key)
    if hit is not None and clock - hit[0] < _CACHE_SECONDS:
        return hit[1]
    try:
        with Session(engine) as db:
            found = problems(db)
    except Exception:
        found = []  # a health banner must never stop a page from showing
    _cached[key] = (clock, found)
    return found
