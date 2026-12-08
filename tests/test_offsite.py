"""Nightly encrypted backups with restic and restoring from them (GL-4, PD-6.5, ARCHITECTURE §18.7). restic is replaced
by a stand-in that records what it is asked and plays the parts the tests need; the real restic, in the real image,
is exercised by scripts/container_check.sh (TC-OPS-15)."""

from __future__ import annotations

import json
import shutil
import stat
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from po_dashboard import cli
from po_dashboard.config import ConfigError, Settings
from po_dashboard.ops import backup, offsite
from po_dashboard.scheduler import loop
from test_backup import populate

NOW = datetime(2026, 12, 3, 2, 30, tzinfo=UTC)
PASSWORD = "correct horse battery staple"


class FakeRestic:
    """Stands in for `subprocess.run` of restic. Plays init, backup (keeps a copy of what it was given), forget,
    check, snapshots and restore; `fail` names a step that exits non-zero with output that must never be shown."""

    def __init__(self, fail: str | None = None) -> None:
        self.calls: list[list[str]] = []
        self.envs: list[dict[str, str]] = []
        self.fail = fail
        self.kept: Path | None = None  # the backup folder, as restic stored it

    def __call__(self, command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        self.calls.append(command)
        self.envs.append(kwargs["env"])
        repo, args = Path(command[command.index("--repo") + 1]), command[command.index("--quiet") + 1 :]
        step = args[0]
        if step == self.fail:
            return subprocess.CompletedProcess(
                command, 1, b"", f"unable to open {repo}/secret-path {PASSWORD}".encode()
            )
        if step == "init":
            (repo / "config").write_text("x")
        elif step == "backup":
            self.kept = repo / "kept"
            shutil.copytree(args[-1], self.kept)
        elif step == "snapshots":
            return subprocess.CompletedProcess(command, 0, json.dumps([{"id": "a"}, {"id": "b"}]).encode(), b"")
        elif step == "restore":
            assert self.kept is not None
            shutil.copytree(self.kept, Path(args[args.index("--target") + 1]) / "data" / "staging")
        return subprocess.CompletedProcess(command, 0, b"", b"")


def set_up(tmp_path: Path, **changes: Any) -> Settings:
    secrets = tmp_path / "secrets"
    secrets.mkdir()
    (secrets / offsite.PASSWORD_SECRET).write_text(PASSWORD)
    (secrets / offsite.PASSWORD_SECRET).chmod(0o400)
    mount = tmp_path / "mnt"
    mount.mkdir()
    values: dict[str, Any] = dict(
        profile="pilot", https=True, secrets_dir=secrets, allowed_hosts=("po.client.example",),
        provider="ollama", approved_providers=("ollama",), data_dir=tmp_path / "data", backup_repo=mount / "po",
    )  # fmt: skip
    settings = Settings(**(values | changes))
    populate(settings)
    return settings


# ---- the nightly run


def test_a_night_makes_a_backup_copies_it_trims_checks_and_leaves_no_staging(tmp_path: Path) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    status = offsite.run_nightly(settings, NOW, restic)
    assert status == offsite.Status(NOW, NOW, None, 2)
    assert [c[c.index("--quiet") + 1] for c in restic.calls] == ["init", "backup", "forget", "check", "snapshots"]
    forget = restic.calls[2]
    assert "--keep-daily" in forget and forget[forget.index("--keep-daily") + 1] == "35" and "--prune" in forget
    assert not (settings.data_dir / offsite.STAGING).exists()  # the staging copy is removed
    assert offsite.read_status(settings) == status and offsite.problems(settings, NOW) == []
    # what restic kept is a whole, checked backup: the database, the manifest and every stored original
    assert restic.kept is not None and (restic.kept / backup.MANIFEST).is_file()


def test_the_password_goes_to_restic_as_a_file_never_in_its_arguments_or_environment(tmp_path: Path) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    offsite.run_nightly(settings, NOW, restic)
    for command in restic.calls:
        assert command[command.index("--password-file") + 1] == str(settings.secrets_dir / offsite.PASSWORD_SECRET)
        assert PASSWORD not in " ".join(command)
    for env in restic.envs:
        assert PASSWORD not in " ".join(env.values()) and not any("PASSWORD" in key for key in env)
        assert set(env) == {"PATH", "RESTIC_CACHE_DIR", "HOME"}  # a cleared environment


def test_the_second_night_does_not_start_the_repository_again(tmp_path: Path) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    offsite.run_nightly(settings, NOW, restic)
    restic.calls.clear()
    offsite.run_nightly(settings, NOW + timedelta(days=1), restic)
    assert "init" not in [c[c.index("--quiet") + 1] for c in restic.calls]


@pytest.mark.parametrize("step", ["init", "backup", "forget", "check"])
def test_a_failing_step_is_recorded_in_fixed_words_and_leaves_no_staging(tmp_path: Path, step: str) -> None:
    settings = set_up(tmp_path)
    good = offsite.run_nightly(settings, NOW - timedelta(days=1), FakeRestic())
    if step == "init":
        shutil.rmtree(settings.backup_repo)
    status = offsite.run_nightly(settings, NOW, FakeRestic(fail=step))
    assert status.last_attempt == NOW and status.last_success == good.last_success  # the old success is kept
    assert status.last_error and PASSWORD not in status.last_error and "secret-path" not in status.last_error
    assert not (settings.data_dir / offsite.STAGING).exists()
    assert offsite.read_status(settings).last_error == status.last_error


def test_without_a_safe_password_file_restic_is_never_started(tmp_path: Path) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    (settings.secrets_dir / offsite.PASSWORD_SECRET).chmod(0o444)  # type: ignore[operator]
    status = offsite.run_nightly(settings, NOW, restic)
    assert restic.calls == [] and "not safe" in (status.last_error or "") and PASSWORD not in (status.last_error or "")
    (settings.secrets_dir / offsite.PASSWORD_SECRET).unlink()  # type: ignore[operator]
    assert "not in the secrets folder" in (offsite.run_nightly(settings, NOW, restic).last_error or "")
    assert restic.calls == []


def test_a_backup_folder_that_is_not_mounted_is_not_made_up(tmp_path: Path) -> None:
    """If the OneDrive folder is missing, writing the repository on the container's own disk would look like a backup
    and protect nothing."""
    settings = set_up(tmp_path, backup_repo=tmp_path / "not-mounted" / "po")
    status = offsite.run_nightly(settings, NOW, FakeRestic())
    assert "mounted" in (status.last_error or "") and not (tmp_path / "not-mounted").exists()


def test_a_repository_that_is_a_network_address_is_refused(tmp_path: Path) -> None:
    restic = FakeRestic()
    for repo in ("sftp:backup@host:/repo", "s3:s3.amazonaws.com/bucket", "rest:https://host/repo"):
        with pytest.raises(offsite.OffsiteError, match="folder"):
            offsite._check_repo(Path(repo))
    with pytest.raises(ConfigError, match="full path"):
        Settings(backup_repo=Path("relative/repo"))
    assert restic.calls == []


# ---- the banner


def test_the_banner_says_when_backups_are_missing_or_old(tmp_path: Path) -> None:
    settings = set_up(tmp_path)
    assert offsite.problems(settings, NOW) == []  # nothing has been tried yet: not a problem on the first day
    never = offsite.Status(NOW - timedelta(hours=40), None, "restic could not copy the backup", None)
    offsite._write_status(settings, never)
    assert "No backup has ever worked" in offsite.problems(settings, NOW)[0]
    old = offsite.Status(NOW - timedelta(hours=1), NOW - timedelta(hours=37), "restic could not copy the backup", 3)
    offsite._write_status(settings, old)
    assert (
        "37 hours" in offsite.problems(settings, NOW)[0]
        and "restic could not copy" in offsite.problems(settings, NOW)[0]
    )
    offsite._write_status(settings, offsite.Status(NOW, NOW - timedelta(hours=35), "x", 3))
    assert offsite.problems(settings, NOW) == []  # within 36 hours


def test_outside_the_owners_mac_no_repository_is_a_banner_and_on_the_mac_it_is_not() -> None:
    assert offsite.problems(Settings(), NOW) == []
    assert "not set up" in offsite.problems(Settings(profile="pilot", https=True, secrets_dir=Path("/s"),
        allowed_hosts=("po.client.example",), provider="ollama", approved_providers=("ollama",)), NOW)[0]  # fmt: skip


def test_a_damaged_status_file_reads_as_nothing_yet(tmp_path: Path) -> None:
    settings = set_up(tmp_path)
    (settings.data_dir / offsite.STATUS_FILE).write_text("not json")
    assert offsite.read_status(settings) == offsite.Status()


# ---- when the loop runs


def test_the_loop_runs_at_the_set_time_soon_after_a_stale_start_and_an_hour_after_a_failure(tmp_path: Path) -> None:
    settings = set_up(tmp_path, backup_time="02:30")
    day = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
    fresh = offsite.Status(day - timedelta(hours=10), day - timedelta(hours=10), None, 5)
    assert offsite.next_run(settings, day, fresh) == datetime(2026, 12, 4, 2, 30, tzinfo=UTC)
    before = datetime(2026, 12, 3, 1, 0, tzinfo=UTC)
    assert offsite.next_run(settings, before, fresh) == datetime(2026, 12, 3, 2, 30, tzinfo=UTC)
    assert offsite.next_run(settings, day, offsite.Status()) == day + timedelta(minutes=2)  # never backed up
    old = offsite.Status(day - timedelta(days=2), day - timedelta(days=2), None, 5)
    assert offsite.next_run(settings, day, old) == day + timedelta(minutes=2)  # a PC that was off
    failed = offsite.Status(day - timedelta(minutes=10), day - timedelta(days=1), "restic could not copy the backup", 5)
    assert offsite.next_run(settings, day, failed) == day + timedelta(minutes=50)


def test_the_loop_does_nothing_without_a_repository(tmp_path: Path) -> None:
    import asyncio

    asyncio.run(asyncio.wait_for(loop.run_backups(Settings(data_dir=tmp_path)), 2))  # returns at once


def test_the_time_of_day_must_be_a_time() -> None:
    for bad in ("2:30", "25:00", "02:61", "night", ""):
        with pytest.raises(ConfigError, match="BACKUP_TIME"):
            Settings(backup_time=bad)


# ---- restoring


def test_a_restore_from_restic_gives_back_the_database_and_every_original(tmp_path: Path) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    offsite.run_nightly(settings, NOW, restic)
    target = tmp_path / "restored"
    report = offsite.restore_from_restic(
        settings.backup_repo,
        settings.secrets_dir / offsite.PASSWORD_SECRET,
        target,
        run=restic,  # type: ignore[operator,arg-type]
    )
    assert report.files == 3 and (target / backup.DB_NAME).is_file()
    originals = sorted(p.name for p in (target / "originals").rglob("*") if p.is_file())
    assert originals == sorted(p.name for p in (settings.data_dir / "originals").rglob("*") if p.is_file())
    assert stat.S_IMODE((target / backup.DB_NAME).stat().st_mode) == 0o600


def test_a_restore_goes_only_into_an_empty_folder_and_names_only_a_snapshot(tmp_path: Path) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    offsite.run_nightly(settings, NOW, restic)
    password = settings.secrets_dir / offsite.PASSWORD_SECRET  # type: ignore[operator]
    with pytest.raises(offsite.OffsiteError, match="empty"):
        offsite.restore_from_restic(settings.backup_repo, password, settings.data_dir, run=restic)  # type: ignore[arg-type]
    restic.calls.clear()
    for bad in ("--target=/etc", "latest; rm -rf /", "../x", ""):
        with pytest.raises(offsite.OffsiteError, match="snapshot"):
            offsite.restore_from_restic(settings.backup_repo, password, tmp_path / "new", bad, run=restic)  # type: ignore[arg-type]
    assert restic.calls == []


def test_the_restore_command_takes_a_restic_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    offsite.run_nightly(settings, NOW, restic)
    monkeypatch.setattr(offsite.subprocess, "run", restic)
    password = settings.secrets_dir / offsite.PASSWORD_SECRET  # type: ignore[operator]
    target = tmp_path / "back"
    args = cli.build_parser().parse_args(
        ["restore", "--from-restic", str(settings.backup_repo), "--password-file", str(password), "--into", str(target)]
    )
    assert cli.run_backup_command(settings, args) == 0 and (target / backup.DB_NAME).is_file()
    nothing = cli.build_parser().parse_args(["restore", "--into", str(tmp_path / "x")])
    assert cli.run_backup_command(settings, nothing) == 1


def test_backup_now_runs_the_nightly_job_and_says_in_fixed_words_how_it_went(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    settings, restic = set_up(tmp_path), FakeRestic()
    monkeypatch.setattr(offsite.subprocess, "run", restic)
    assert cli.run_backup_now(settings) == 0
    assert "Backed up. 2 copies are kept" in capsys.readouterr().out
    assert offsite.read_status(settings).last_success is not None  # the same record the banner reads
    assert offsite.problems(settings, offsite.read_status(settings).last_success) == []  # type: ignore[arg-type]
    failing = FakeRestic(fail="backup")
    monkeypatch.setattr(offsite.subprocess, "run", failing)
    assert cli.run_backup_now(settings) == 1
    shown = capsys.readouterr()
    assert "did not work" in shown.err and PASSWORD not in shown.out + shown.err and str(tmp_path) not in shown.err
    (tmp_path / "other").mkdir()
    assert cli.run_backup_now(set_up(tmp_path / "other", backup_repo=None)) == 1  # no repository set: it says so
