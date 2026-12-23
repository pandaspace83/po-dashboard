"""Settings read from the environment, with safe defaults.

Rules enforced here, not left to the caller:
- the app listens on this machine's own address, in every profile; whatever is in front of it on the same machine
  (Tailscale, Caddy) does the TLS and the access control (NFR-09, DEC-28, DEC-101 (2));
- a deployment profile (`local`, `pilot`, `production`) is chosen explicitly, and the app refuses to start when its
  settings do not match it (ARCHITECTURE §18.3);
- the AI provider in use must be on the client's approved list, and the model server of a local model must be on this
  machine (DEC-01, DEC-98 (3)).
"""

from __future__ import annotations

import ipaddress
import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK_NAMES = {"localhost"}
DEFAULT_MODEL = "qwen2.5:14b-instruct"  # DEC-05
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_PORT = 8000
PROFILES = ("local", "pilot", "production")
# Providers the gateway can call (§18.6). Anthropic only outside the local profile, once the client approves it.
KNOWN_PROVIDERS = frozenset({"ollama", "anthropic"})
_PLAIN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,99}")  # a tenant GUID or domain, an app GUID: safe in an address
_GUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
EFFORTS = ("low", "medium", "high", "xhigh", "max")  # Claude's effort levels; the bake-off picks one (GL-2)
# The cloud server's backups (§19.5): a container in an Azure storage account, as restic names it. Azure's own rules:
# a container is 3 to 63 lower-case letters, digits and single dashes; an account, 3 to 24 lower-case letters, digits.
AZURE_REPO = re.compile(r"azure:[a-z0-9](?:[a-z0-9]|-(?=[a-z0-9])){2,62}:/[A-Za-z0-9/_.-]*")
STORAGE_ACCOUNT = re.compile(r"[a-z0-9]{3,24}")


class ConfigError(ValueError):
    """A setting breaks a rule the app keeps (local only, loopback only)."""


def is_loopback_host(host: str) -> bool:
    """True for 127.0.0.0/8, ::1 and localhost; false for anything reachable from the network."""
    if host.lower() in LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def default_data_dir() -> Path:
    """Per-user data folder on the Mac's own storage, outside the repo and outside iCloud (ARCHITECTURE §11)."""
    return Path.home() / "Library" / "Application Support" / "PO Dashboard"


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = DEFAULT_PORT
    data_dir: Path = default_data_dir()
    model: str = DEFAULT_MODEL
    ollama_url: str = DEFAULT_OLLAMA_URL
    # Extra names the app answers to (the office Mac's name, DEC-28). Loopback names are always allowed.
    allowed_hosts: tuple[str, ...] = ()
    https: bool = False  # true once HTTPS is on; makes the cookie Secure
    profile: str = "local"  # DEC-101 (2): local (the owner's Mac), pilot (the client's PC), production (the server)
    provider: str = "ollama"  # the AI provider in use (DEC-98)
    approved_providers: tuple[str, ...] = ("ollama",)  # approved in writing by the client; set outside local
    secrets_dir: Path | None = None  # a folder of read-only secret files; none means the macOS Keychain (§18.4)
    effort: str | None = None  # Anthropic only: the effort level the bake-off picked
    daily_token_limit: int | None = None  # Anthropic only: past it, documents wait for the next day (§18.6)
    # The restic repository for nightly backups: a folder (§18.7), or azure:CONTAINER:/ on the cloud server (§19.5).
    backup_repo: str | None = None  # none: no nightly backup
    backup_account: str | None = None  # with azure: only, the storage account's name
    backup_time: str = "02:30"  # client time, 24-hour
    graph_tenant_id: str | None = None  # Microsoft 365 (§18.4, §18.5): plain settings; the certificate key is a secret
    graph_client_id: str | None = None
    entra_tenant_id: str | None = None  # production's Microsoft sign-in (§19.3): its own app registration
    entra_client_id: str | None = None

    @property
    def microsoft_sign_in(self) -> bool:
        """People sign in with Microsoft and the app's passwords are off: the production profile only (DEC-109)."""
        return self.profile == "production"

    @property
    def public_names(self) -> tuple[str, ...]:
        return tuple(h.lower() for h in self.allowed_hosts if not is_loopback_host(h))

    @property
    def session_cookie(self) -> str:
        """`__Host-`: a browser takes it only over HTTPS and only from this exact host."""
        return "__Host-po_session" if self.microsoft_sign_in else "po_session"

    @property
    def accepted_hosts(self) -> frozenset[str]:
        return frozenset({"127.0.0.1", "localhost", "::1", *(h.lower() for h in self.allowed_hosts)})

    def __post_init__(self) -> None:
        if not is_loopback_host(self.host):
            raise ConfigError(
                f"host {self.host!r} is not this machine's own address. Network access needs sign-in "
                "and HTTPS first (DEC-20, DEC-28) and is not built yet."
            )
        ollama_host = urlparse(self.ollama_url).hostname or ""
        if not is_loopback_host(ollama_host):
            raise ConfigError(
                f"the model server {self.ollama_url!r} is not on this machine; models stay local (DEC-01)."
            )
        if not 1 <= self.port <= 65535:
            raise ConfigError(f"port {self.port} is not valid")
        self._check_profile()
        self._check_microsoft_sign_in()
        self._check_provider()
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", self.backup_time):
            raise ConfigError("PO_DASHBOARD_BACKUP_TIME must be a time like 02:30")
        self._check_backup_repo()
        for value in (self.graph_tenant_id, self.graph_client_id):
            if value is not None and not _PLAIN_ID.fullmatch(value):
                raise ConfigError("a Microsoft 365 tenant id or app id holds only letters, digits, dots and dashes")

    def _check_profile(self) -> None:
        if self.profile not in PROFILES:
            raise ConfigError(f"profile {self.profile!r} is not one of {', '.join(PROFILES)}")
        if self.profile == "local":
            return
        if not self.https:
            raise ConfigError(f"the {self.profile} profile needs HTTPS on (PO_DASHBOARD_HTTPS=1) behind its proxy")
        if self.secrets_dir is None:
            raise ConfigError(f"the {self.profile} profile reads its secrets from files: set PO_DASHBOARD_SECRETS_DIR")
        if not [h for h in self.allowed_hosts if not is_loopback_host(h)]:
            raise ConfigError(
                f"the {self.profile} profile needs the name people reach the app by (PO_DASHBOARD_ALLOWED_HOSTS)"
            )

    def _check_backup_repo(self) -> None:
        repo, account = self.backup_repo, self.backup_account
        if repo is not None and repo.startswith("azure:"):
            if self.profile != "production":
                raise ConfigError("PO_DASHBOARD_BACKUP_REPO: an azure: repository is for the cloud server only (§19.5)")
            if not AZURE_REPO.fullmatch(repo):
                raise ConfigError("PO_DASHBOARD_BACKUP_REPO must look like azure:restic:/ (the container, then a path)")
            if account is None or not STORAGE_ACCOUNT.fullmatch(account):
                raise ConfigError("an azure: repository needs PO_DASHBOARD_BACKUP_ACCOUNT, the storage account's name")
            return
        if repo is not None and not repo.startswith("/"):
            raise ConfigError("PO_DASHBOARD_BACKUP_REPO must be a full path")
        if account is not None:
            raise ConfigError("PO_DASHBOARD_BACKUP_ACCOUNT is only for an azure: repository")

    def _check_microsoft_sign_in(self) -> None:
        if not self.microsoft_sign_in:
            return
        for name, value in (("TENANT", self.entra_tenant_id), ("CLIENT", self.entra_client_id)):
            if not value or not _GUID.fullmatch(value.lower()):
                raise ConfigError(
                    f"the production profile needs PO_DASHBOARD_ENTRA_{name}_ID: the 36-character id, not a name"
                )
        if len(self.public_names) != 1:  # Microsoft's return address is built from it
            raise ConfigError("the production profile answers to exactly one public name (PO_DASHBOARD_ALLOWED_HOSTS)")

    def _check_provider(self) -> None:
        if self.provider not in KNOWN_PROVIDERS:
            known = ", ".join(sorted(KNOWN_PROVIDERS))
            raise ConfigError(f"AI provider {self.provider!r} is not built yet (known: {known})")
        if self.provider not in self.approved_providers:
            raise ConfigError(f"AI provider {self.provider!r} is not on the client's approved list (DEC-98)")
        if self.provider == "ollama":
            if self.model.startswith("claude-"):
                raise ConfigError(f"model {self.model!r} is not served by Ollama")
            return
        if self.profile == "local":
            raise ConfigError(
                "the local profile uses Ollama only; Anthropic is for the pilot and production (§18.6), and the "
                "bake-off script calls it with the made-up golden set"
            )
        if not self.model.startswith("claude-"):
            raise ConfigError(f"model {self.model!r} is not a Claude model: set PO_DASHBOARD_MODEL")
        if self.effort not in EFFORTS:
            raise ConfigError(f"set PO_DASHBOARD_EFFORT to one of {', '.join(EFFORTS)} (the bake-off's pick)")
        if self.daily_token_limit is None or self.daily_token_limit <= 0:
            raise ConfigError("set PO_DASHBOARD_DAILY_TOKEN_LIMIT: a daily token ceiling is required with Anthropic")

    @classmethod
    def from_env(cls) -> Settings:
        env = os.environ
        if env.get("PO_DASHBOARD_PROFILE", "local") != "local":
            for name in ("PO_DASHBOARD_PROVIDER", "PO_DASHBOARD_APPROVED_PROVIDERS"):  # no default outside local
                if not env.get(name):
                    raise ConfigError(f"{name} must be set explicitly in the {env['PO_DASHBOARD_PROFILE']} profile")
        return cls(
            host=env.get("PO_DASHBOARD_HOST", "127.0.0.1"),
            port=int(env.get("PO_DASHBOARD_PORT", DEFAULT_PORT)),
            data_dir=Path(env["PO_DASHBOARD_DATA"]) if "PO_DASHBOARD_DATA" in env else default_data_dir(),
            model=env.get("PO_DASHBOARD_MODEL", DEFAULT_MODEL),
            ollama_url=env.get("PO_DASHBOARD_OLLAMA_URL", DEFAULT_OLLAMA_URL),
            allowed_hosts=tuple(h for h in env.get("PO_DASHBOARD_ALLOWED_HOSTS", "").split(",") if h.strip()),
            https=env.get("PO_DASHBOARD_HTTPS") == "1",
            profile=env.get("PO_DASHBOARD_PROFILE", "local"),
            secrets_dir=Path(env["PO_DASHBOARD_SECRETS_DIR"]) if env.get("PO_DASHBOARD_SECRETS_DIR") else None,
            provider=env.get("PO_DASHBOARD_PROVIDER", "ollama"),
            approved_providers=tuple(
                p.strip() for p in env.get("PO_DASHBOARD_APPROVED_PROVIDERS", "ollama").split(",") if p.strip()
            ),
            effort=env.get("PO_DASHBOARD_EFFORT") or None,
            daily_token_limit=_whole(env.get("PO_DASHBOARD_DAILY_TOKEN_LIMIT")),
            backup_repo=env.get("PO_DASHBOARD_BACKUP_REPO") or None,
            backup_account=env.get("PO_DASHBOARD_BACKUP_ACCOUNT") or None,
            backup_time=env.get("PO_DASHBOARD_BACKUP_TIME", "02:30"),
            graph_tenant_id=env.get("PO_DASHBOARD_GRAPH_TENANT_ID") or None,
            graph_client_id=env.get("PO_DASHBOARD_GRAPH_CLIENT_ID") or None,
            entra_tenant_id=env.get("PO_DASHBOARD_ENTRA_TENANT_ID") or None,
            entra_client_id=env.get("PO_DASHBOARD_ENTRA_CLIENT_ID") or None,
        )


def _whole(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(value.replace("_", "").replace(",", ""))
    except ValueError:
        raise ConfigError("PO_DASHBOARD_DAILY_TOKEN_LIMIT must be a whole number") from None
