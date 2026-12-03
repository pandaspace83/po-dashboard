"""Secrets as read-only files for the pilot and production (ARCHITECTURE §18.4, DEC-101)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from po_dashboard.config import Settings
from po_dashboard.secrets_store import FileSecrets, Keychain, SecretsError, open_secrets


def secret(folder: Path, name: str, value: str, mode: int = 0o400) -> None:
    path = folder / name
    path.write_text(value)
    path.chmod(mode)


def test_a_secret_file_is_read_and_a_missing_one_is_none(tmp_path: Path) -> None:
    secret(tmp_path, "anthropic-key", "sk-test\n")
    store = FileSecrets(tmp_path)
    assert store.get("anthropic-key") == "sk-test"
    assert store.get("graph-key") is None


@pytest.mark.parametrize("mode", [0o440, 0o444, 0o604, 0o640])
def test_a_secret_other_users_can_read_is_refused_without_showing_it(tmp_path: Path, mode: int) -> None:
    secret(tmp_path, "anthropic-key", "sk-SHOULD-NOT-APPEAR", mode)
    with pytest.raises(SecretsError, match="owner-only") as caught:
        FileSecrets(tmp_path).get("anthropic-key")
    assert "SHOULD-NOT-APPEAR" not in str(caught.value)


def test_a_link_or_a_folder_in_place_of_a_secret_is_refused(tmp_path: Path) -> None:
    secret(tmp_path, "real", "x")
    os.symlink(tmp_path / "real", tmp_path / "linked")
    (tmp_path / "folder").mkdir()
    for name in ("linked", "folder"):
        with pytest.raises(SecretsError, match="plain file"):
            FileSecrets(tmp_path).get(name)


@pytest.mark.parametrize("name", ["../etc/passwd", "a/b", ".hidden", "", "x" * 300])
def test_a_secret_name_cannot_leave_the_folder(tmp_path: Path, name: str) -> None:
    with pytest.raises(SecretsError, match="valid secret name"):
        FileSecrets(tmp_path).get(name)


def test_the_app_never_writes_or_erases_a_file_secret(tmp_path: Path) -> None:
    store = FileSecrets(tmp_path)
    with pytest.raises(SecretsError, match="install script"):
        store.put("anthropic-key", "x")
    with pytest.raises(SecretsError, match="install script"):
        store.forget("anthropic-key")
    assert list(tmp_path.iterdir()) == []


def test_the_profile_picks_the_store(tmp_path: Path) -> None:
    assert isinstance(open_secrets(Settings()), Keychain)
    assert isinstance(open_secrets(Settings(secrets_dir=tmp_path)), FileSecrets)
