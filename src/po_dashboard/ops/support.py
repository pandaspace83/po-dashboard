"""The support bundle and the watch's verdict (GL-5, ARCHITECTURE §18.12, OPERATIONS §18).

`bundle()` is one JSON object of counts, times and fixed words: how the app is doing, with **no document text, no
subject, no file name, no mailbox address, no person's name and no secret** (DEC-13). It is what the client's person
can send, and what the watch on the owner's Mac reads over the tailnet. `judge()` is plain code over that object: it
says what needs a look, in words, and never changes anything.
"""

from __future__ import annotations

import importlib.metadata
import json
import re
import shutil
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from po_dashboard.config import Settings
from po_dashboard.db.alerts import Alert
from po_dashboard.db.mail import Extraction, Mailbox, ScanState, SourceDocument
from po_dashboard.intake import worker
from po_dashboard.models import llm
from po_dashboard.ops import offsite
from po_dashboard.scheduler import health

LOG_LINES = 200
_ADDRESS = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")
STALE_SCAN_MINUTES = 30  # NFR-05
STALE_BACKUP_HOURS = 36  # §18.7

Finding = tuple[str, str]  # ("red" or "amber" or "ok", words)


def _masked(text: str) -> str:
    return _ADDRESS.sub("<address>", text)


def _since(now: datetime, then: datetime, unit: int) -> int:
    """Whole minutes (unit 60) or hours (unit 3600) from `then` to `now`, whether or not `then` carries a zone."""
    return int((now - then.replace(tzinfo=then.tzinfo or now.tzinfo)).total_seconds() // unit)


def _counts(db: Session, column: Any) -> dict[str, int]:
    return {str(k): int(n) for k, n in db.execute(select(column, func.count()).group_by(column)) if k is not None}


def _log_tail(settings: Settings) -> list[str]:
    try:
        lines = (settings.data_dir / "logs" / "app.log").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return [_masked(line)[:300] for line in lines[-LOG_LINES:]]


def bundle(settings: Settings, engine: Engine, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    day_ago, week_ago = now - timedelta(hours=24), now - timedelta(days=7)
    with Session(engine) as db:
        boxes = []
        for box in db.scalars(select(Mailbox).where(Mailbox.state != "disconnected")):
            scans = list(db.scalars(select(ScanState).where(ScanState.mailbox_id == box.id)))
            wins = [s.last_success for s in scans if s.last_success is not None]
            errors = [s.last_error for s in scans if s.last_error]
            boxes.append({
                "provider": box.provider, "state": box.state,
                "minutes_since_success": _since(now, max(wins), 60) if wins else None,
                "failures": max((s.failures for s in scans), default=0),
                "error": _masked(errors[0]) if errors else None,
            })  # fmt: skip
        calls = db.execute(
            select(func.count(), func.avg(Extraction.seconds), func.sum(Extraction.prompt_tokens),
                   func.sum(Extraction.reply_tokens), func.sum(Extraction.retries))
            .where(Extraction.finished_at >= week_ago)
        ).one()  # fmt: skip
        banner = [_masked(line) for line in health.problems(db, now)]
        out: dict[str, Any] = {
            "made_at": now.isoformat(timespec="seconds"),
            "app_version": importlib.metadata.version("po-dashboard"),
            "profile": settings.profile, "provider": settings.provider, "model": settings.model,
            "effort": settings.effort, "daily_token_limit": settings.daily_token_limit,
            "tokens_today": llm.tokens_today(settings),
            "mailboxes": boxes,
            "documents": _counts(db, SourceDocument.state),
            "extractions": _counts(db, Extraction.state),
            "failed_last_24h": db.scalar(select(func.count()).select_from(Extraction)
                                         .where(Extraction.state == "failed", Extraction.finished_at >= day_ago)) or 0,
            "review": _counts(db, Extraction.review_state),
            "alerts": _counts(db, Alert.state),
            "alerts_open_by_rule": {str(k): int(n) for k, n in db.execute(
                select(Alert.rule, func.count()).where(Alert.state == "open").group_by(Alert.rule))},
            "model_calls_7d": {
                "calls": int(calls[0] or 0), "avg_seconds": round(float(calls[1] or 0), 1),
                "prompt_tokens": int(calls[2] or 0), "reply_tokens": int(calls[3] or 0), "retries": int(calls[4] or 0),
            },
            "banner": banner,
            "reader_sandbox": worker.sandbox_present(),
        }  # fmt: skip
    status = offsite.read_status(settings)
    out["backup"] = {
        "configured": settings.backup_repo is not None,
        "hours_since_success": (
            int((now - status.last_success.replace(tzinfo=now.tzinfo)).total_seconds() // 3600)
            if status.last_success
            else None
        ),
        "last_error": _masked(status.last_error) if status.last_error else None,
        "snapshots": status.snapshots,
    }
    total, _, free = shutil.disk_usage(settings.data_dir)
    out["disk"] = {"free_gb": round(free / 1e9, 1), "free_percent": round(100 * free / total)}
    db_file = settings.data_dir / "po-dashboard.db"
    out["database_mb"] = round(db_file.stat().st_size / 1e6, 1) if db_file.exists() else None
    out["log_tail"] = _log_tail(settings)
    return out


def judge(found: dict[str, Any]) -> list[Finding]:
    """What needs a look, most urgent first. 'ok' lines say what was checked and found fine."""
    out: list[Finding] = []

    def add(level: str, words: str) -> None:
        out.append((level, words))

    boxes = found.get("mailboxes") or []
    if not boxes:
        add("amber", "no mailbox is connected")
    for box in boxes:
        minutes = box.get("minutes_since_success")
        if box.get("state") != "connected":
            add("red", f"a mailbox is {box.get('state')}")
        elif minutes is None:
            add("red", "a mailbox has never been read successfully")
        elif minutes > STALE_SCAN_MINUTES:
            add("red", f"mail was last read {minutes} minutes ago")
        elif box.get("failures", 0) >= 3:
            add("amber", f"the mailbox scan failed {box['failures']} times in a row ({box.get('error')})")
        else:
            add("ok", f"mail was read {minutes} minutes ago")
    if not found.get("reader_sandbox", False):
        add("red", "the safe reader is not available: documents wait (DEC-101)")
    backup = found.get("backup") or {}
    if backup.get("configured"):
        hours = backup.get("hours_since_success")
        if hours is None:
            add("red", "no backup has ever succeeded")
        elif hours > STALE_BACKUP_HOURS:
            add("red", f"the last good backup was {hours} hours ago")
        else:
            add("ok", f"the last good backup was {hours} hours ago")
    elif found.get("profile") != "local":
        add("red", "backups are not set up")
    free = (found.get("disk") or {}).get("free_percent")
    if free is not None:
        add("red" if free < 10 else "amber" if free < 20 else "ok", f"{free}% of the disk is free")
    limit, used = found.get("daily_token_limit"), found.get("tokens_today", 0)
    if limit:
        share = round(100 * used / limit)
        add("red" if share >= 100 else "amber" if share >= 80 else "ok", f"{share}% of today's token ceiling is used")
    if found.get("failed_last_24h", 0) > 5:
        add("amber", f"{found['failed_last_24h']} documents failed to read in the last 24 hours")
    if (found.get("extractions") or {}).get("queued", 0) > 50:
        add("amber", f"{found['extractions']['queued']} documents are queued for the model")
    for line in found.get("banner") or []:
        add("amber", f"the app's own banner says: {line}")
    return sorted(out, key=lambda f: {"red": 0, "amber": 1, "ok": 2}[f[0]])


def judge_main(text: str, out: Any = None) -> int:
    """Reads a bundle (JSON) and prints the verdict. Exit code 1 if anything is red, 0 otherwise."""
    out = out or sys.stdout
    try:
        found = json.loads(text)
    except ValueError:
        print("RED  the bundle could not be read", file=out)
        return 1
    findings = judge(found)
    for level, words in findings:
        print(f"{level.upper():5} {words}", file=out)
    print(f"({found.get('app_version', '?')}, made {found.get('made_at', '?')})", file=out)
    return 1 if any(level == "red" for level, _ in findings) else 0


def write(settings: Settings, engine: Engine, to: Path | None) -> None:
    text = json.dumps(bundle(settings, engine), indent=2, sort_keys=True)
    if to is None:
        sys.stdout.write(text + "\n")
    else:
        to.write_text(text + "\n", encoding="utf-8")


__all__: Sequence[str] = ["bundle", "judge", "judge_main", "write"]
