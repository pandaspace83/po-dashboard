# ruff: noqa: S108 (a throwaway check inside a container: its own tmpfs)
"""Run inside the app container by scripts/azure_backup_check.sh (TC-OPS-27): the real restic, the real image, the
cloud server's settings, signing in through the stand-in metadata service and writing to the storage emulator.
Synthetic bytes only, a throwaway password. Prints `ok: ...` per check.

`nights`: two nights, a wrong password, a restore, and `azure:` refused outside production. `damaged`: the next night,
after the check has deleted the repository's config as an attacker or a mistake could."""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from po_dashboard.config import ConfigError, Settings
from po_dashboard.db.migrate import upgrade
from po_dashboard.intake.store import FileStore
from po_dashboard.ops import backup, offsite


def check(ok: bool, words: str) -> None:
    if not ok:
        print(f"FAIL: {words}")
        sys.exit(1)
    print(f"ok: {words}")


NIGHT = datetime(2026, 12, 3, 2, 30, tzinfo=UTC)
MARKER = b"Subject: Check\n\nPO 4500777 secret-marker-for-the-encryption-check\n"
secrets = Path(os.environ["PO_DASHBOARD_SECRETS_DIR"])
settings = Settings.from_env()
password = secrets / offsite.PASSWORD_SECRET

if sys.argv[1:] == ["nights"]:
    secrets.mkdir(mode=0o700, exist_ok=True)
    password.write_text("throwaway password for the check")
    password.chmod(0o400)
    upgrade(settings).dispose()
    digest, _ = FileStore(settings.data_dir / "originals").put(MARKER)
    repo = offsite.repository(settings)
    check(settings.profile == "production" and repo.in_azure, "the cloud server's settings name the container in Azure")

    first = offsite.run_nightly(settings, NIGHT)
    check(first.last_error is None and first.snapshots == 1, f"the first night works ({first.last_error})")
    cache = settings.data_dir / offsite.CACHE
    check(cache.is_dir() and any(cache.rglob("*")), "restic keeps its cache on the data disk")
    check(not (settings.data_dir / offsite.STAGING).exists(), "the staging copy is removed")
    check(offsite.problems(settings, NIGHT) == [], "the banner is quiet after a good night")
    second = offsite.run_nightly(settings, NIGHT + timedelta(days=1))
    check(second.last_error is None and second.snapshots == 2, "a second night adds a copy, reading back another part")
    saved = json.loads((settings.data_dir / offsite.STATUS_FILE).read_text())
    check(set(saved) == {"last_attempt", "last_success", "last_error", "snapshots"}, "the record holds fixed fields")

    wrong = secrets / "wrong"
    wrong.write_text("not the password")
    wrong.chmod(0o400)
    try:
        offsite.restore_from_restic(repo, wrong, Path("/tmp/refused"))
        refused = False
    except offsite.OffsiteError as problem:
        refused = str(problem) == "restic could not restore the copy"
    check(refused, "a wrong password opens nothing and the message holds no restic output")

    target = Path("/tmp/restored")
    report = offsite.restore_from_restic(repo, password, target)
    check((target / backup.DB_NAME).is_file() and report.files == 1, "the latest copy restores from Azure")
    check((target / "originals" / digest[:2] / digest).read_bytes() == MARKER, "byte for byte the original stored")

    os.environ["PO_DASHBOARD_PROFILE"] = "pilot"
    try:
        Settings.from_env()
        outside = False
    except ConfigError as problem:
        outside = "cloud server only" in str(problem)
    check(outside, "the same settings in the pilot profile are refused")
    print("All nightly checks passed.")
elif sys.argv[1:] == ["damaged"]:
    tomorrow = datetime.now(UTC) + timedelta(days=1)  # after backup-now's copy, which has today's real time
    broken = offsite.run_nightly(settings, tomorrow)
    # restic finds no config, so the app asks it to create the repository; restic sees the keys and refuses
    check(broken.last_error == "restic could not create the repository", f"a damaged repository is a failed night "
          f"({broken.last_error}), and restic does not start a new one beside the old")  # fmt: skip
    later = tomorrow + offsite.STALE_AFTER + timedelta(hours=1)
    check(offsite.problems(settings, later) != [], "and the banner says so")
    print("All damage checks passed.")
else:
    sys.exit("usage: container_azure_checks.py nights | damaged")
