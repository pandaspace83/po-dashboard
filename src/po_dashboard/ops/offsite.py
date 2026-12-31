"""Nightly encrypted backups with restic, and restoring from them (GL-4, PD-6.5, ARCHITECTURE §18.7).

Each night the app makes the same backup folder `ops/backup.py` makes by hand (a consistent copy of the database, every
stored original checked against its hash, a manifest) into a staging folder inside the data folder, copies it into a
restic repository with `restic backup`, trims the repository to 35 daily copies, checks it, and removes the staging
folder. restic encrypts and compresses, stores each file once, and only the night's changes after the first night.

Rules this module keeps:
- The repository's password is a secret file (§18.4). It is given to restic as a file name, never in the environment,
  an argument, a log or an error message, and the copy the app reads is checked like any other secret.
- Retention is restic's `forget --keep-daily 35 --prune` on its own repository. That is the one place the app removes
  backups, and the owner approved it with the design (2026-12-02); nothing else is ever pruned. The copies are grouped
  by host alone: each night's folder has a new name, and restic's default grouping (host and folders) made each night
  a group of one that was never trimmed (DEF-068). Each copy carries the night's own time, in UTC.
- Every run is recorded in a small file in the data folder (when, and whether it worked), with fixed words only: no
  message text, no path of a document, no restic output. Past 36 hours with no success the banner says so.
- restic is called with a list of arguments (no shell), a cleared environment and fixed addresses; a repository that is
  a network address is refused, because the pilot's repository is a folder (§18.7). The one exception is the cloud
  server's container in Azure, `azure:` in the production profile only (§19.5): restic then signs in as the server's
  own identity and nothing else, keeps its cache on the data disk, and each night reads back a thirtieth of the data.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from po_dashboard.config import AZURE_REPO, STORAGE_ACCOUNT, Settings
from po_dashboard.ops import backup
from po_dashboard.secrets_store import FileSecrets, SecretsError

log = logging.getLogger(__name__)

PASSWORD_SECRET = "backup-password"  # noqa: S105 - the secret's file name, not a password
STATUS_FILE = "backup-status.json"
STAGING = "backup-staging"
KEEP_DAILY = 35
STALE_AFTER = timedelta(hours=36)
RETRY_AFTER = timedelta(hours=1)
STEP_SECONDS = 4 * 3600  # one restic step; a first copy of several GB to a OneDrive folder can be slow
RESTIC = "restic"
_REPO_SCHEMES = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")  # sftp:, s3:, rest:, b2: ...
CACHE = "restic-cache"  # in the data folder, beside the database: on the data disk, and outside every backup
READ_BACK_PARTS = 30  # Azure: each night reads back one part, so every stored byte is read once a month
NO_REPOSITORY = 10  # restic's exit code when there is no repository at that address (restic 0.17 and later)


class OffsiteError(RuntimeError):
    """A nightly backup or a restore from one failed. The message is fixed words: never restic's output."""


Runner = Callable[..., subprocess.CompletedProcess[bytes]]


@dataclass(frozen=True)
class Repository:
    """Where restic keeps the copies: a folder (the pilot's OneDrive folder, §18.7) or a container in the backup
    storage account (the cloud server, §19.5). Made by `repository`, which checks it."""

    location: str
    account: str | None = None  # Azure only: the storage account
    cache: Path | None = None  # Azure only: restic's cache, on the data disk

    @property
    def in_azure(self) -> bool:
        return self.account is not None


@dataclass(frozen=True)
class Status:
    last_attempt: datetime | None = None
    last_success: datetime | None = None
    last_error: str | None = None
    snapshots: int | None = None


# ---------------------------------------------------------------- the record


def _status_path(settings: Settings) -> Path:
    return settings.data_dir / STATUS_FILE


def read_status(settings: Settings) -> Status:
    try:
        saved = json.loads(_status_path(settings).read_text(encoding="utf-8"))

        def moment(key: str) -> datetime | None:
            return datetime.fromisoformat(saved[key]) if saved.get(key) else None

        return Status(
            moment("last_attempt"),
            moment("last_success"),
            saved["last_error"] if isinstance(saved.get("last_error"), str) else None,
            saved["snapshots"] if isinstance(saved.get("snapshots"), int) else None,
        )
    except (OSError, ValueError, TypeError, KeyError):
        return Status()


def _write_status(settings: Settings, status: Status) -> None:
    path = _status_path(settings)
    part = path.with_name(path.name + ".part")
    saved = {
        "last_attempt": status.last_attempt.isoformat() if status.last_attempt else None,
        "last_success": status.last_success.isoformat() if status.last_success else None,
        "last_error": status.last_error,
        "snapshots": status.snapshots,
    }
    part.write_text(json.dumps(saved), encoding="utf-8")
    os.replace(part, path)


def problems(settings: Settings, now: datetime) -> list[str]:
    """Banner sentences (§18.7): backups not set up outside the owner's Mac, or no success for 36 hours."""
    if settings.backup_repo is None:
        if settings.profile == "local":
            return []  # the owner's Mac is backed up by hand (OPERATIONS)
        return ["Nightly backups are not set up: nothing protects the data if this machine fails."]
    status = read_status(settings)
    if status.last_success is None:
        if status.last_attempt is not None and now - status.last_attempt > STALE_AFTER:
            return ["No backup has ever worked: the data is not protected. Check the backup folder and password."]
        return []
    if now - status.last_success > STALE_AFTER:
        hours = int((now - status.last_success).total_seconds() // 3600)
        return [f"No successful backup for {hours} hours ({status.last_error or 'no reason recorded'})."]
    return []


# ---------------------------------------------------------------- restic


def password_file(settings: Settings) -> Path:
    """The secret file holding the repository's password, checked like any secret (owner-only, a plain file)."""
    if settings.secrets_dir is None:
        raise OffsiteError("backups need the secrets folder (PO_DASHBOARD_SECRETS_DIR)")
    try:
        if FileSecrets(settings.secrets_dir).get(PASSWORD_SECRET) is None:
            raise OffsiteError("the backup password is not in the secrets folder")
    except SecretsError as problem:
        raise OffsiteError(f"the backup password file is not safe to use ({problem})") from None
    return settings.secrets_dir / PASSWORD_SECRET


def repository(settings: Settings, location: str | None = None) -> Repository:
    """The repository the settings name, or `location` (a restore's --from-restic), checked: a full path to a folder,
    or, in the production profile only, `azure:` with the storage account from the settings. Any other network address
    is refused."""
    location = location if location is not None else settings.backup_repo
    if location is None:
        raise OffsiteError("no backup repository is set")
    if location.startswith("azure:"):
        if settings.profile != "production":
            raise OffsiteError("an azure: repository is for the cloud server only")
        if not AZURE_REPO.fullmatch(location):
            raise OffsiteError("an azure: repository looks like azure:restic:/")
        if settings.backup_account is None or not STORAGE_ACCOUNT.fullmatch(settings.backup_account):
            raise OffsiteError("an azure: repository needs the storage account (PO_DASHBOARD_BACKUP_ACCOUNT)")
        return Repository(location, settings.backup_account, settings.data_dir / CACHE)
    if _REPO_SCHEMES.match(location):
        raise OffsiteError("the backup repository must be a folder, not a network address")
    if not location.startswith("/"):
        raise OffsiteError("the backup repository must be a full path")
    return Repository(location)


def _restic(
    repo: Repository, password: Path, args: list[str], run: Runner, *, step: str, also_fine: tuple[int, ...] = ()
) -> subprocess.CompletedProcess[bytes]:
    command = [RESTIC, "--repo", repo.location, "--password-file", str(password), "--quiet"]
    scratch = tempfile.gettempdir()
    env = {"PATH": "/usr/bin:/bin", "RESTIC_CACHE_DIR": os.path.join(scratch, "restic-cache"), "HOME": scratch,
           "TZ": "UTC"}  # fmt: skip
    if repo.in_azure:
        # Only the server's own identity, asked of Azure's metadata service: never a key, a CLI's or the environment's
        # sign-in. The tier is named because restic otherwise sends it empty, which Azurite refuses (Azure ignores it).
        command += ["-o", "azure.access-tier=Hot"]
        env |= {"AZURE_ACCOUNT_NAME": str(repo.account), "AZURE_TOKEN_CREDENTIALS": "ManagedIdentityCredential"}
        env["RESTIC_CACHE_DIR"] = str(repo.cache)
    try:
        done = run([*command, *args], capture_output=True, timeout=STEP_SECONDS, env=env, cwd="/", check=False)
    except subprocess.TimeoutExpired:
        raise OffsiteError(f"restic took too long to {step}") from None
    except OSError:
        raise OffsiteError("restic is not installed") from None
    if done.returncode != 0 and done.returncode not in also_fine:  # restic's words are not kept: they can hold a path
        raise OffsiteError(f"restic could not {step}")
    return done


def _initialised(repo: Repository, password: Path, run: Runner) -> bool:
    if not repo.in_azure:
        return (Path(repo.location) / "config").is_file()
    found = _restic(repo, password, ["cat", "config"], run, step="reach the repository", also_fine=(NO_REPOSITORY,))
    return found.returncode == 0


def _check_args(repo: Repository, now: datetime) -> list[str]:
    """restic's check reads the repository's structure; in Azure it also reads back one part of the stored data, a
    different part each night, so a store that has quietly lost data shows within a month."""
    if not repo.in_azure:
        return ["check"]
    return ["check", "--read-data-subset", f"{now.toordinal() % READ_BACK_PARTS + 1}/{READ_BACK_PARTS}"]


def run_nightly(settings: Settings, now: datetime, run: Runner | None = None) -> Status:
    """One nightly backup. Records the result either way; raises nothing a caller must handle (it is logged and shown
    on the banner), and returns the new status."""
    run = run or subprocess.run
    previous = read_status(settings)
    try:
        repo = repository(settings)
        password = password_file(settings)
        staging = settings.data_dir / STAGING
        shutil.rmtree(staging, ignore_errors=True)  # only the folder this job makes, left by an earlier run that died
        report = None
        try:
            if repo.cache is not None:
                repo.cache.mkdir(exist_ok=True, mode=0o700)
            else:
                folder = Path(repo.location)
                if not folder.parent.is_dir():
                    raise OffsiteError("the backup folder is not there (is it mounted?)")
                folder.mkdir(exist_ok=True, mode=0o700)
            report = backup.create_backup(settings, staging, now=now, label="nightly", inside_data_folder=True)
            if not _initialised(repo, password, run):
                _restic(repo, password, ["init"], run, step="create the repository")
            night = now.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")
            _restic(repo, password, ["backup", "--host", "po-dashboard", "--tag", "nightly", "--time", night,
                    str(report.folder)], run, step="copy the backup")  # fmt: skip
            _restic(repo, password, ["forget", "--host", "po-dashboard", "--group-by", "host", "--keep-daily",
                    str(KEEP_DAILY), "--prune"], run, step="trim old copies")  # fmt: skip
            _restic(repo, password, _check_args(repo, now), run, step="check the repository")
            listed = _restic(repo, password, ["snapshots", "--json"], run, step="list the copies")
            count = len(json.loads(listed.stdout))
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        status = Status(now, now, None, count)
        log.info("backup: %s stored originals copied, %s copies kept", report.files, count)
    except (OffsiteError, backup.BackupError, ValueError, OSError) as problem:
        reason = str(problem) if isinstance(problem, OffsiteError) else f"the backup failed ({type(problem).__name__})"
        log.warning("backup failed: %s", reason)
        status = Status(now, previous.last_success, reason[:200], previous.snapshots)
    _write_status(settings, status)
    return status


def next_run(settings: Settings, now: datetime, status: Status | None = None) -> datetime:
    """When the loop should run next: a failed run is tried again in an hour; a backup older than a day (a restart, a
    PC that was off) runs soon; otherwise the next time of day set in the settings."""
    status = status or read_status(settings)
    if status.last_attempt is not None and status.last_error is not None:
        return status.last_attempt + RETRY_AFTER
    hour, minute = (int(part) for part in settings.backup_time.split(":"))
    due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if due <= now:
        due += timedelta(days=1)
    if status.last_success is None or now - status.last_success > timedelta(hours=24):
        return min(due, now + timedelta(minutes=2))
    return due


# ---------------------------------------------------------------- restoring


def restore_from_restic(
    repo: Repository, password: Path, data_dir: Path, snapshot: str = "latest", run: Runner | None = None
) -> backup.Report:
    """Restore a restic copy (from `repository`) into a new, empty data folder. The backup folder inside is verified
    first, as for a folder backup (`backup.restore_backup`), and nothing existing is touched."""
    run = run or subprocess.run
    if not re.fullmatch(r"latest|[0-9a-f]{8,64}", snapshot):
        raise OffsiteError("a snapshot is 'latest' or its id")
    if (data_dir / backup.DB_NAME).exists() or (data_dir / backup.ORIGINALS).exists():
        raise OffsiteError("that data folder already has a database or stored originals: restore into an empty one")
    # On the data disk, where it is going: in the container /tmp is memory, too small for years of originals (DEF-080)
    backup.private_folder(data_dir, data_dir)
    with tempfile.TemporaryDirectory(prefix=".po-restore-", dir=data_dir) as scratch:
        _restic(repo, password, ["restore", snapshot, "--target", scratch], run, step="restore the copy")
        found = sorted(Path(scratch).rglob(backup.MANIFEST))
        if len(found) != 1:
            raise OffsiteError("the copy does not hold exactly one backup")
        try:
            return backup.restore_backup(found[0].parent, data_dir)
        except backup.BackupError as problem:
            raise OffsiteError(str(problem)) from None
