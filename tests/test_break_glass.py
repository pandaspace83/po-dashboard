"""The break-glass sign-in of the production profile (ARCHITECTURE §19.3, OPEN-56; TC-SEC-14)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard import cli
from po_dashboard.auth import breakglass, service
from po_dashboard.config import ConfigError, Settings
from po_dashboard.db.base import utcnow
from po_dashboard.db.migrate import upgrade
from po_dashboard.db.models import AppUser
from po_dashboard.web import create_app
from test_entra_signin import BUYER, CODE_SECRET, ORIGIN, World, csrf, production, secrets_folder, signed_in

pytestmark = pytest.mark.filterwarnings("ignore:response_mode='form_post':UserWarning")
PASSWORD = "an emergency phrase 42"
PAGE = "/sign-in/emergency"
SECRET = b"12345678901234567890"  # CODE_SECRET, decoded
BOSS_OID = "abababab-abab-abab-abab-abababababab"


@pytest.fixture
def world(tmp_path: Path) -> Iterator[World]:
    made = World(tmp_path)
    yield made
    made.engine.dispose()


def admin_browser(world: World) -> TestClient:
    client = world.browser()
    world.sign_in(client, oid=BOSS_OID, preferred_username="boss@example.com")
    return client


def set_password(client: TestClient, password: str = PASSWORD, again: str | None = None) -> Any:
    data = {"csrf_token": csrf(client), "new": password, "again": password if again is None else again}
    return client.post("/admin/break-glass/password", data=data, headers=ORIGIN)


def run(world: World, action: str) -> int:
    with Session(world.engine) as db:
        return cli.run_break_glass(db, action, microsoft=True)


def code(steps: int = 0) -> str:
    return breakglass.code_at(SECRET, int(utcnow().timestamp()) // 30 + steps)


def attempt(client: TestClient, password: str = PASSWORD, digits: str | None = None) -> Any:
    form = client.get(PAGE)
    token = re.search(r'name="csrf_token" value="([^"]+)"', form.text).group(1)  # type: ignore[union-attr]
    data = {"csrf_token": token, "password": password, "code": code() if digits is None else digits}
    return client.post(PAGE, data=data, headers=ORIGIN)


@pytest.fixture
def ready(world: World) -> World:
    assert set_password(admin_browser(world)).status_code == 303
    run(world, "open")
    return world


def test_the_codes_are_rfc_6238s() -> None:
    assert [breakglass.code_at(SECRET, t // 30) for t in (59, 1111111109, 2000000000)] == ["287082", "081804", "279037"]


def test_closed_until_opened_on_the_server(world: World) -> None:
    client = world.browser()
    assert client.get(PAGE).status_code == 404
    with pytest.raises(service.AuthError, match="in People first"):
        run(world, "open")
    set_password(admin_browser(world))
    assert client.get(PAGE).status_code == 404
    client.cookies.set("po_csrf", "t")
    data = {"csrf_token": "t", "password": PASSWORD, "code": code()}
    assert client.post(PAGE, data=data, headers=ORIGIN).status_code == 404
    run(world, "open")
    assert client.get(PAGE).status_code == 200
    run(world, "close")
    assert client.get(PAGE).status_code == 404


def test_it_closes_by_itself_after_an_hour(ready: World) -> None:
    with Session(ready.engine) as db:
        now = utcnow()
        assert breakglass.is_open(db, now + timedelta(minutes=59))
        assert not breakglass.is_open(db, now + timedelta(minutes=61))


def test_both_factors_get_in_as_an_admin(ready: World) -> None:
    client = ready.browser()
    done = attempt(client)
    assert done.status_code == 303 and "__Host-po_session=" in done.headers["set-cookie"]
    assert signed_in(client) and client.get("/admin/users").status_code == 200
    assert ready.audits()[-1] == "break_glass_sign_in"


@pytest.mark.parametrize("wrong", [{"password": "not the phrase"}, {"digits": "000000"}, {"digits": "abc"}])
def test_one_factor_is_not_enough(ready: World, wrong: dict[str, str]) -> None:
    client = ready.browser()
    refused = attempt(client, **wrong)
    assert refused.status_code == 401 and "password or the code" in refused.text and not signed_in(client)
    assert ready.audits()[-1] == "break_glass_failed"


def test_a_code_works_once_and_a_phone_may_be_one_step_off(ready: World) -> None:
    earlier = code(-1)
    assert attempt(ready.browser(), digits=earlier).status_code == 303
    assert attempt(ready.browser(), digits=earlier).status_code == 401  # seen over a shoulder
    assert attempt(ready.browser(), digits=code(1)).status_code == 303
    assert attempt(ready.browser(), digits=code(-3)).status_code == 401


def test_five_wrong_tries_lock_it_and_opening_again_clears_that(ready: World) -> None:
    client = ready.browser()
    for _ in range(5):
        attempt(client, password="wrong")
    locked = attempt(client)
    assert locked.status_code == 401 and "Too many" in locked.text and not signed_in(client)
    assert "break_glass_locked" in ready.audits()
    run(ready, "open")
    assert attempt(client).status_code == 303


def test_closing_ends_its_sessions_and_so_does_a_new_password(ready: World) -> None:
    client = ready.browser()
    attempt(client)
    run(ready, "close")
    assert not signed_in(client)
    run(ready, "open")
    again = ready.browser()
    attempt(again, digits=code(1))
    assert signed_in(again)
    assert set_password(admin_browser(ready), "another emergency phrase 7").status_code == 303
    assert not signed_in(again)


def test_only_an_admin_signed_in_with_microsoft_sets_the_password(ready: World) -> None:
    emergency = ready.browser()
    attempt(emergency)
    refused = set_password(emergency, "taken over by someone 9")
    assert refused.status_code == 400 and "signed in with Microsoft" in refused.text
    buyer = ready.browser()
    ready.sign_in(buyer)
    assert set_password(buyer).status_code == 403


@pytest.mark.parametrize(("password", "again"), [("short", "short"), (PASSWORD, "different phrase 1")])
def test_a_weak_or_mistyped_password_is_refused(world: World, password: str, again: str) -> None:
    assert set_password(admin_browser(world), password, again).status_code == 400
    with Session(world.engine) as db:
        assert breakglass.account(db) is None


def test_it_is_not_a_person(ready: World) -> None:
    client = admin_browser(ready)
    page = client.get("/admin/users").text
    assert "Its password is <strong>set</strong>" in page and ">break-glass<" not in page
    with Session(ready.engine) as db:
        hidden = breakglass.account(db)
        boss = service.find_user(db, "boss@example.com")
        assert hidden is not None and boss is not None
        hidden_id = hidden.id
        with pytest.raises(service.AuthError, match="last admin"):
            service.set_role(db, boss, "buyer")
        with pytest.raises(service.InvalidCredentials):  # the password page of another profile never takes it
            service.sign_in(db, breakglass.ACCOUNT, PASSWORD)
    for action in ("disable", "unlink", "role"):
        data = {"csrf_token": csrf(client), "role": "buyer"}
        assert client.post(f"/admin/users/{hidden_id}/{action}", data=data, headers=ORIGIN).status_code == 404


def test_every_admin_is_told_when_it_is_open_and_after_it_was_used(world: World) -> None:
    boss = admin_browser(world)
    assert "emergency sign-in page is open" not in boss.get("/").text
    set_password(boss)
    run(world, "open")
    assert "emergency sign-in page is open" in boss.get("/").text
    buyer = world.browser()
    world.sign_in(buyer, oid="12121212-1212-1212-1212-121212121212", preferred_username=BUYER)
    assert "emergency" not in buyer.get("/").text
    attempt(world.browser())
    run(world, "close")
    after = boss.get("/").text
    assert "page is open" not in after and "used the emergency sign-in" in after
    later = utcnow() + timedelta(days=8)
    assert breakglass.banner(world.engine, later) == []


def test_no_password_or_code_secret_is_stored_or_shown(ready: World) -> None:
    client = ready.browser()
    attempt(client)
    with Session(ready.engine) as db:
        kept = db.scalar(select(AppUser).where(AppUser.break_glass.is_(True)))
        assert kept is not None and kept.password_hash.startswith("$argon2id$") and kept.totp_secret_sealed is None
    assert CODE_SECRET not in client.get("/admin/users").text + client.get("/admin/audit").text


@pytest.mark.parametrize("value", [None, "", "TOOSHORT", "not base32 at all !!"])
def test_production_does_not_start_without_a_good_code_secret(tmp_path: Path, value: str | None) -> None:
    folder = secrets_folder(tmp_path)
    path = folder / breakglass.SECRET_NAME
    path.chmod(0o600)
    path.unlink()
    if value is not None:
        path.write_text(value)
        path.chmod(0o400)
    settings = production(tmp_path, folder)
    with pytest.raises(ConfigError, match=breakglass.SECRET_NAME):
        create_app(settings, upgrade(settings))


def test_local_and_pilot_have_no_emergency_page_or_command(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    engine = upgrade(settings)
    client = TestClient(create_app(settings, engine), base_url="http://127.0.0.1", follow_redirects=False)
    assert client.get(PAGE).status_code == 404
    with Session(engine) as db, pytest.raises(service.AuthError, match="passwords"):
        cli.run_break_glass(db, "open", microsoft=False)
    engine.dispose()
