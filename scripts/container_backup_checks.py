# ruff: noqa: S108 (a throwaway check inside a container: its own tmpfs)
"""Run inside the app container by scripts/container_check.sh (TC-OPS-15): the real restic, the real image. Synthetic
bytes only, a throwaway password, a throwaway repository on a memory disk. Prints `ok: ...` per check."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from po_dashboard.config import Settings
from po_dashboard.intake.store import FileStore
from po_dashboard.ops import backup, offsite


def check(ok: bool, words: str) -> None:
    if not ok:
        print(f"FAIL: {words}")
        sys.exit(1)
    print(f"ok: {words}")


secrets = Path("/tmp/s")
secrets.mkdir(mode=0o700, exist_ok=True)
(secrets / offsite.PASSWORD_SECRET).write_text("throwaway password for the check")
(secrets / offsite.PASSWORD_SECRET).chmod(0o400)
marker = b"Subject: Check\n\nPO 4500777 secret-marker-for-the-encryption-check\n"
digest, _ = FileStore(Path("/data/originals")).put(marker)

settings = Settings.from_env()
check(settings.backup_repo == "/mnt/backup/po", "the repository is the mounted backup folder")
repo = offsite.repository(settings)
night = datetime(2026, 12, 3, 2, 30, tzinfo=UTC)
status = offsite.run_nightly(settings, night)
check(status.last_error is None and status.snapshots == 1, f"the first night works ({status.last_error})")
check(not (settings.data_dir / offsite.STAGING).exists(), "the staging copy is removed")
check(offsite.problems(settings, night) == [], "the banner is quiet after a good night")

everything = b"".join(p.read_bytes() for p in Path("/mnt/backup/po").rglob("*") if p.is_file())
check(b"secret-marker-for-the-encryption-check" not in everything, "nothing readable is in the repository (encrypted)")
check(b"PO 4500777" not in everything, "no document text is in it either")

next_night = offsite.run_nightly(settings, night + timedelta(days=1))
check(next_night.last_error is None and next_night.snapshots == 2, "a second night adds a copy")
again = offsite.run_nightly(settings, night + timedelta(days=1, hours=1))  # a retry, an hour later: a new folder name
check(again.last_error is None and again.snapshots == 2, "a second run on a day leaves one copy for it (DEF-068)")

wrong = secrets / "wrong"
wrong.write_text("not the password")
wrong.chmod(0o400)
try:
    offsite.restore_from_restic(repo, wrong, Path("/tmp/refused"))
    refused = False
except offsite.OffsiteError as problem:
    refused = "could not" in str(problem) and "password" not in str(problem).lower()
check(refused, "a wrong password opens nothing and the message holds no restic output")

target = Path("/tmp/restored")
report = offsite.restore_from_restic(repo, secrets / offsite.PASSWORD_SECRET, target)
check((target / backup.DB_NAME).is_file() and report.files >= 1, "the latest copy restores")
restored = target / "originals" / digest[:2] / digest
check(restored.read_bytes() == marker, "a restored original is byte for byte the one stored")

(Path(repo.location) / "config").unlink()  # a damaged repository must show, not pass
broken = offsite.run_nightly(settings, night + timedelta(days=2))
check(
    broken.last_error is not None and "password" not in broken.last_error.lower(),
    "a damaged repository is a failed night",
)
check(
    offsite.problems(settings, night + timedelta(days=2) + offsite.STALE_AFTER + timedelta(hours=1)) != [],
    "and the banner says so",
)
print("All backup checks passed.")
