"""Deployment profiles and the approved-provider list (DEC-101 (2), DEC-98 (3); ARCHITECTURE §18.3, §18.6)."""

from __future__ import annotations

from pathlib import Path

import pytest

from po_dashboard.config import ConfigError, Settings

PILOT = {
    "profile": "pilot", "https": True, "allowed_hosts": ("pc.tail1234.ts.net",), "secrets_dir": Path("/run/secrets"),
}


def test_the_default_profile_is_local_and_keeps_today_rules() -> None:
    s = Settings()
    assert (s.profile, s.provider, s.https) == ("local", "ollama", False)
    with pytest.raises(ConfigError, match="not this machine"):
        Settings(host="0.0.0.0")  # noqa: S104


def test_an_unknown_profile_is_refused() -> None:
    with pytest.raises(ConfigError, match="profile"):
        Settings(profile="staging")


@pytest.mark.parametrize("profile", ["pilot", "production"])
def test_pilot_and_production_need_https_and_a_public_name(profile: str) -> None:
    ids = {"entra_tenant_id": "11111111-1111-1111-1111-111111111111",
           "entra_client_id": "22222222-2222-2222-2222-222222222222"}  # fmt: skip
    extra = ids if profile == "production" else {}
    assert Settings(**{**PILOT, "profile": profile, **extra}).profile == profile
    with pytest.raises(ConfigError, match="HTTPS"):
        Settings(**{**PILOT, "profile": profile, "https": False})
    with pytest.raises(ConfigError, match="ALLOWED_HOSTS"):
        Settings(**{**PILOT, "profile": profile, "allowed_hosts": ()})
    with pytest.raises(ConfigError, match="ALLOWED_HOSTS"):
        Settings(**{**PILOT, "profile": profile, "allowed_hosts": ("localhost",)})


def test_the_app_never_listens_on_a_network_address_in_any_profile() -> None:
    with pytest.raises(ConfigError, match="not this machine"):
        Settings(**PILOT, host="0.0.0.0")  # noqa: S104


def test_a_provider_that_is_not_approved_or_not_built_is_refused() -> None:
    with pytest.raises(ConfigError, match="approved"):
        Settings(provider="ollama", approved_providers=())
    with pytest.raises(ConfigError, match="not built"):
        Settings(provider="other-cloud", approved_providers=("other-cloud",))


def test_outside_local_provider_settings_must_be_explicit(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("PO_DASHBOARD_PROVIDER", "PO_DASHBOARD_APPROVED_PROVIDERS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PO_DASHBOARD_PROFILE", "pilot")
    monkeypatch.setenv("PO_DASHBOARD_HTTPS", "1")
    monkeypatch.setenv("PO_DASHBOARD_ALLOWED_HOSTS", "pc.tail1234.ts.net")
    monkeypatch.setenv("PO_DASHBOARD_SECRETS_DIR", "/run/secrets")
    with pytest.raises(ConfigError, match="PO_DASHBOARD_PROVIDER"):
        Settings.from_env()
    monkeypatch.setenv("PO_DASHBOARD_PROVIDER", "ollama")
    with pytest.raises(ConfigError, match="APPROVED_PROVIDERS"):
        Settings.from_env()
    monkeypatch.setenv("PO_DASHBOARD_APPROVED_PROVIDERS", "ollama")
    assert Settings.from_env().profile == "pilot"


@pytest.mark.parametrize("profile", ["pilot", "production"])
def test_pilot_and_production_need_a_secrets_folder(profile: str) -> None:
    with pytest.raises(ConfigError, match="SECRETS_DIR"):
        Settings(**{**PILOT, "profile": profile, "secrets_dir": None})


# The pilot's AI settings (PB.2, owner 2026-12-28): Claude, Sonnet-class, pinned by name, no routing, a daily ceiling.
PILOT_AI = {"provider": "anthropic", "approved_providers": ("anthropic",), "model": "claude-sonnet-5-5",
            "effort": "medium", "daily_token_limit": 2_000_000}  # fmt: skip


def test_the_pilot_starts_with_exactly_the_agreed_ai_settings() -> None:
    s = Settings(**PILOT, **PILOT_AI)
    assert (s.provider, s.approved_providers, s.model) == ("anthropic", ("anthropic",), "claude-sonnet-5-5")


@pytest.mark.parametrize("change,match", [
    ({"approved_providers": ("ollama",)}, "approved list"),
    ({"daily_token_limit": None}, "DAILY_TOKEN_LIMIT"),
    ({"effort": None}, "EFFORT"),
    ({"model": "qwen2.5:14b-instruct"}, "not a Claude model"),
])  # fmt: skip
def test_the_pilot_refuses_a_wrong_ai_setting_by_name(change: dict[str, object], match: str) -> None:
    with pytest.raises(ConfigError, match=match):
        Settings(**PILOT, **{**PILOT_AI, **change})


def test_the_install_notes_and_the_pilot_settings_agree() -> None:
    ops = (Path(__file__).resolve().parent.parent / "docs" / "OPERATIONS.md").read_text()
    for value in ("--model claude-sonnet-5-5", "--effort medium", "--daily-token-limit 2000000"):
        assert value in ops, value
