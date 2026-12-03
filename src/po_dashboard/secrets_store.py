"""Where secrets live (ARCHITECTURE §18.4, DEC-101).

On the owner's Mac a secret is in the macOS Keychain. On the client's PC and server it is a read-only file in a folder
the install script fills in: one file per secret, owned by the app's user, readable by that user only. A secret is
never an environment variable (it would show in `docker inspect` and crash reports), a log line, the repo, an image or
the database. The app never writes a pilot or production secret: `put` and `forget` refuse, so a bug or a hostile
document cannot plant or erase one.
"""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from po_dashboard.config import Settings

SERVICE = "po-dashboard"
_SAFE_NAME = re.compile(r"[A-Za-z0-9._:@-]{1,200}")


class SecretsError(Exception):
    """A secret could not be read or may not be changed. Fixed words: never the secret, never its path's contents."""


class Secrets(Protocol):
    def get(self, name: str) -> str | None: ...
    def put(self, name: str, value: str) -> None: ...
    def forget(self, name: str) -> None: ...


class Keychain:
    """The macOS Keychain through `keyring`."""

    def get(self, name: str) -> str | None:
        import keyring

        return keyring.get_password(SERVICE, name)

    def put(self, name: str, value: str) -> None:
        import keyring

        keyring.set_password(SERVICE, name, value)

    def forget(self, name: str) -> None:
        import keyring
        from keyring.errors import PasswordDeleteError

        try:
            keyring.delete_password(SERVICE, name)
        except PasswordDeleteError:
            pass


class FileSecrets:
    """Secrets as files in a folder (a Docker or systemd secrets folder). Read only, and strict about who can read them:
    a file that is a link, is not a plain file, or can be read by anyone but its owner is refused, so a loose
    permission is found on the first start rather than after a leak."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def _path(self, name: str) -> Path:
        if not _SAFE_NAME.fullmatch(name) or name.startswith("."):
            raise SecretsError("that is not a valid secret name")
        return self.folder / name

    def get(self, name: str) -> str | None:
        path = self._path(name)
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        except OSError:
            raise SecretsError("a secret file could not be read") from None
        if not stat.S_ISREG(info.st_mode):
            raise SecretsError(f"the secret {name!r} is not a plain file")
        if info.st_mode & 0o077:
            raise SecretsError(f"the secret {name!r} can be read by other users: make it owner-only (mode 0400)")
        if hasattr(os, "getuid") and info.st_uid != os.getuid():
            raise SecretsError(f"the secret {name!r} is not owned by the app's user")
        try:
            return path.read_text(encoding="utf-8").strip() or None
        except (OSError, UnicodeDecodeError):
            raise SecretsError("a secret file could not be read") from None

    def put(self, name: str, value: str) -> None:
        raise SecretsError("secrets are set by the install script, never by the app")

    def forget(self, name: str) -> None:
        raise SecretsError("secrets are removed by the install script, never by the app")


def open_secrets(settings: Settings) -> Secrets:
    """The store the profile calls for: files in `settings.secrets_dir` outside the local profile, else the Keychain."""
    if settings.secrets_dir is not None:
        return FileSecrets(settings.secrets_dir)
    return Keychain()
