"""The cloud server's front door (TC-OPS-24; ARCHITECTURE 19.3; PT-B.2.4), as written in the files. What it does when
attacked is checked against the built image by scripts/caddy_check.sh, which needs Docker and runs in CI."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CADDY = ROOT / "deploy" / "caddy"


def _settings(name: str) -> str:
    lines = (CADDY / name).read_text().splitlines()
    return "\n".join(line for line in lines if not line.lstrip().startswith("#"))


def _production() -> dict:
    return yaml.safe_load((ROOT / "deploy" / "compose.production.yaml").read_text())["services"]


def test_the_front_door_has_no_admin_interface_no_access_log_and_opens_443_only() -> None:
    text = _settings("Caddyfile")
    wanted = ("admin off", "persist_config off", "auto_https disable_redirects", "protocols h1 h2")
    for line in (*wanted, "strict_sni_host on", "max_size 3MB", "request>uri delete", "request>headers delete"):
        assert line in text, line
    sites = re.findall(r"^(\S+) \{$", text, re.MULTILINE)
    assert sites == ["{$PO_DASHBOARD_PUBLIC_NAME}"], "one site, the configured name"
    assert re.findall(r"reverse_proxy (\S+)", text) == ["127.0.0.1:8000"]
    forbidden = r"^\s*(log|file_server|root|trusted_proxies|tls internal)\b(?! default)"
    assert not re.search(forbidden, text, re.MULTILINE)
    assert "disable_http_challenge" in _settings("tls.caddy") and "internal" not in _settings("tls.caddy")


def test_the_front_door_container_is_not_root_and_can_write_only_its_certificate() -> None:
    caddy = _production()["caddy"]
    assert caddy["user"] == "10002:10002" and caddy["read_only"] is True and caddy["cap_drop"] == ["ALL"]
    assert "cap_add" not in caddy and "privileged" not in caddy and "ports" not in caddy
    assert caddy["security_opt"] == ["no-new-privileges:true"]
    assert caddy["volumes"] == ["/srv/po-data/caddy:/data"], "no secrets, no app data"
    assert set(caddy["environment"]) == {"PO_DASHBOARD_PUBLIC_NAME"}
    first_start = (ROOT / "deploy" / "azure" / "cloud-init.yaml").read_text()
    assert "net.ipv4.ip_unprivileged_port_start = 443" in first_start
    assert "chown 10002:10002 /srv/po-data/caddy && chmod 0700 /srv/po-data/caddy" in first_start
    assert "chown root:root /srv/po-data && chmod 0755 /srv/po-data" in first_start


def test_the_production_app_answers_to_the_one_name_caddy_answers_to() -> None:
    services = _production()
    app = services["app"]
    assert app["environment"]["PO_DASHBOARD_PROFILE"] == "production"
    caddy_name = services["caddy"]["environment"]["PO_DASHBOARD_PUBLIC_NAME"]
    assert app["environment"]["PO_DASHBOARD_ALLOWED_HOSTS"] == caddy_name
    assert "/srv/po-data/app:/data" in app["volumes"] and "/run/po-dashboard/secrets:/run/secrets:ro" in app["volumes"]


def test_the_front_door_is_built_from_pinned_parts_and_has_no_shell() -> None:
    text = (CADDY / "Dockerfile").read_text()
    stages = re.findall(r"^FROM (\S+)", text, re.MULTILINE)
    assert re.fullmatch(r"golang:1\.27\.[5-9]\S*@sha256:[0-9a-f]{64}", stages[0]) and stages[-1] == "scratch"
    assert "GOTOOLCHAIN=local" in text and "go mod verify" in text and "USER 10002:10002" in text
    modules = (CADDY / "go.mod").read_text()
    assert re.search(r"^go 1\.27\.[5-9]$", modules, re.MULTILINE), "the Go fixes of 2026-12-08 (DEC-109)"
    assert "modules/standard" not in re.sub(r"//[^\n]*", "", (CADDY / "main.go").read_text())
