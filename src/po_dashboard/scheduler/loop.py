"""The scanner's clock (PD-3.4): an asyncio task inside the app that runs one scan every few minutes (DEC-12).

The scan itself is ordinary blocking code, so it runs in a worker thread and the web pages stay responsive. A scan
that is still running when the next tick arrives is skipped by the scanner's own guard, not queued."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from sqlalchemy import Engine

from po_dashboard.config import Settings
from po_dashboard.extraction.again import Rematcher
from po_dashboard.extraction.runner import Extractor
from po_dashboard.ops import offsite
from po_dashboard.rules import alerts
from po_dashboard.scheduler.scanner import Scanner

log = logging.getLogger("po_dashboard.scanner")

INTERVAL_SECONDS = 300  # ARCHITECTURE §2: every 5 minutes


async def run_forever(scanner: Scanner, interval: float = INTERVAL_SECONDS) -> None:
    """Scan, wait, repeat until cancelled. A scan that raises is logged by type and the loop carries on."""
    while True:
        try:
            report = await asyncio.to_thread(scanner.scan)
            if report.ran and (report.stored or report.errors):
                log.info("scan: %s stored, %s read, %s errors", report.stored, report.read, len(report.errors))
            wait = 5 if report.more else interval  # more waiting: carry on soon, not in five minutes
        except Exception as problem:
            log.warning("scan crashed: %s", type(problem).__name__)
            wait = interval
        await asyncio.sleep(wait)


# The extractor's pace: straight on to the next document after one, a short rest when nothing is due, a longer one
# while the model server cannot be reached (nothing is counted against any document for that).
IDLE_SECONDS, MODEL_DOWN_SECONDS = 5.0, 60.0


async def run_extractor(extractor: Extractor, idle: float = IDLE_SECONDS, down: float = MODEL_DOWN_SECONDS) -> None:
    """Recover what a crash left half-read, then read queued documents one at a time until cancelled. Apart from the
    scanner, so mail keeps arriving while the model works (DEC-54)."""
    try:
        await asyncio.to_thread(extractor.recover)
    except Exception as problem:
        log.warning("extractor recovery failed: %s", type(problem).__name__)
    while True:
        try:
            outcome = await asyncio.to_thread(extractor.run_once)
            wait = {"idle": idle, "model_down": down}.get(outcome.kind, 0.0)
        except Exception as problem:
            log.warning("extractor crashed: %s", type(problem).__name__)
            wait = idle
        await asyncio.sleep(wait)


async def run_rematch(rematcher: Rematcher, interval: float = IDLE_SECONDS) -> None:
    """Try Unmatched documents again soon after a PO or a vendor domain arrives (DEC-115 (4)). Almost always one short
    look that finds nothing changed."""
    while True:
        try:
            await asyncio.to_thread(rematcher.run_if_changed)
        except Exception as problem:
            log.warning("matching again failed: %s", type(problem).__name__)
        await asyncio.sleep(interval)


# The alert rules' pace (ARCHITECTURE §8): once an hour, so a date passing raises its alert; a person's change runs them
# at once (rules/alerts.refresh_quietly). A run that fails, for a busy database say, is tried again in a minute.
RULES_SECONDS, RULES_RETRY_SECONDS = 3600.0, 60.0


async def run_rules(engine: Engine, interval: float = RULES_SECONDS, retry: float = RULES_RETRY_SECONDS) -> None:
    """Run the rules at start, then every `interval` until cancelled. Only counts are logged."""
    while True:
        try:
            outcome = await asyncio.to_thread(alerts.refresh_in, engine)
            if outcome.changed:
                log.info("alerts: %s raised, %s back, %s cleared, %s open", outcome.raised, outcome.reopened,
                         outcome.cleared, outcome.open)  # fmt: skip
            wait = interval
        except Exception as problem:
            log.warning("alert rules failed: %s", type(problem).__name__)
            wait = retry
        await asyncio.sleep(wait)


async def run_backups(settings: Settings) -> None:
    """Nightly encrypted backup (§18.7): at the time in settings, soon after a start that finds the last one old, and
    an hour after a failure. Only when a repository is set. Never raises; the result is on the banner."""
    if settings.backup_repo is None:
        return
    while True:
        try:
            now = datetime.now().astimezone()  # the machine's time zone is the client's (§18.1)
            due = offsite.next_run(settings, now)
            await asyncio.sleep(max(0.0, (due - now).total_seconds()))
            await asyncio.to_thread(offsite.run_nightly, settings, datetime.now().astimezone())
        except Exception as problem:
            log.warning("backup loop failed: %s", type(problem).__name__)
            await asyncio.sleep(offsite.RETRY_AFTER.total_seconds())
