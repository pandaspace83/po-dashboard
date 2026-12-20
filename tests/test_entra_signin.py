"""Sign in with Microsoft, through the real app and the real MSAL, against a pretend Microsoft (ARCHITECTURE §19.3,
DEC-109; TC-SEC-11, 12, 13). Made-up ids, people and keys only."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import logging
import re
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from alembic import command
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from po_dashboard import cli
from po_dashboard.auth import breakglass, microsoft, service
from po_dashboard.config import ConfigError, Settings
from po_dashboard.db.engine import make_engine
from po_dashboard.db.migrate import alembic_config, upgrade
from po_dashboard.db.models import AppUser, AuditLog
from po_dashboard.web import create_app
from test_entra_token import APP, KEY, OID, TENANT, Keys, jwks, token

# pytest resets warning filters, so the one `auth/microsoft.py` sets is repeated here
pytestmark = pytest.mark.filterwarnings("ignore:response_mode='form_post':UserWarning")
NAME = "app.example.test"
CODE_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # noqa: S105  # RFC 6238's published test secret
BASE = f"https://{NAME}"
ORIGIN = {"Origin": BASE}
CALLBACK = "/sign-in/microsoft/callback"
BUYER = "buyer@example.com"


class Answer:
    def __init__(self, body: dict[str, Any], status: int = 200) -> None:
        self.status_code, self.text, self.headers = status, json.dumps(body), {}

    def raise_for_status(self) -> None:
        assert self.status_code < 400


class PretendMicrosoft:
    """MSAL's HTTP client: the tenant's discovery document and its token endpoint."""

    def __init__(self) -> None:
        self.claims: dict[str, Any] = {}
        self.sent: dict[str, str] = {}  # what the app's sign-in address asked for
        self.posted: list[dict[str, Any]] = []
        self.refuse = False
        self.id_token = ""

    def get(self, url: str, **kwargs: Any) -> Answer:
        base = f"https://login.microsoftonline.com/{TENANT}"
        assert url.startswith("https://login.microsoftonline.com/"), url
        return Answer({
            "authorization_endpoint": f"{base}/oauth2/v2.0/authorize", "token_endpoint": f"{base}/oauth2/v2.0/token",
            "issuer": f"{base}/v2.0",
        })  # fmt: skip

    def post(self, url: str, data: dict[str, Any] | None = None, **kwargs: Any) -> Answer:
        assert url.startswith(f"https://login.microsoftonline.com/{TENANT}/")
        sent = dict(data or {})
        self.posted.append(sent)
        if self.refuse:
            return Answer({"error": "invalid_grant", "error_description": "made-up refusal"}, 400)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(sent["code_verifier"].encode()).digest()).rstrip(b"=")
        assert challenge.decode() == self.sent["code_challenge"]  # PKCE: the verifier of this very sign-in
        self.id_token = token(**{"nonce": self.sent["nonce"], **self.claims})
        body = {"access_token": "made-up", "id_token": self.id_token, "token_type": "Bearer", "expires_in": 3600}
        return Answer(body)

    def close(self) -> None:
        return None


def secrets_folder(tmp_path: Path, certificate: bool = True) -> Path:
    folder = tmp_path / "secrets"
    folder.mkdir()
    if certificate:
        pem = KEY.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        ).decode()
        for name, value in (
            (microsoft.CERT_KEY, pem), (microsoft.THUMBPRINT_KEY, "AB" * 20), (breakglass.SECRET_NAME, CODE_SECRET),
        ):  # fmt: skip
            (folder / name).write_text(value)
            (folder / name).chmod(0o400)
    return folder


def production(tmp_path: Path, secrets: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data", profile="production", https=True, allowed_hosts=(NAME,), secrets_dir=secrets,
        entra_tenant_id=TENANT, entra_client_id=APP,
    )  # fmt: skip


class World:
    def __init__(self, tmp_path: Path) -> None:
        self.settings = production(tmp_path, secrets_folder(tmp_path))
        self.engine = upgrade(self.settings)
        with Session(self.engine) as db:
            service.create_user(db, "boss@example.com", "admin", microsoft=True)
            service.create_user(db, BUYER, "buyer", microsoft=True)
        self.app = create_app(self.settings, self.engine)
        self.microsoft = PretendMicrosoft()
        keys = Keys(f"https://login.microsoftonline.com/{TENANT}/discovery/v2.0/keys", jwks())
        self.app.state.microsoft = microsoft.Microsoft(
            self.app.state.secrets, TENANT, APP, f"{BASE}{CALLBACK}", http_client=self.microsoft, keys=keys
        )

    def browser(self) -> TestClient:
        return TestClient(self.app, base_url=BASE, follow_redirects=False)

    def start(self, client: TestClient) -> str:
        """Press "Sign in with Microsoft"; returns the state Microsoft would send back."""
        gone = client.get("/sign-in/microsoft")
        assert gone.status_code == 303, gone.text
        self.microsoft.sent = {k: v[0] for k, v in parse_qs(urlsplit(gone.headers["location"]).query).items()}
        return self.microsoft.sent["state"]

    def sign_in(self, client: TestClient | None = None, **claims: Any):  # noqa: ANN201
        client = client or self.browser()
        self.microsoft.claims = claims
        state = self.start(client)
        return client.get(CALLBACK, params={"code": "made-up-code", "state": state})

    def audits(self) -> list[str]:
        with Session(self.engine) as db:
            return [row.action for row in db.scalars(select(AuditLog).order_by(AuditLog.id))]

    def person(self, email: str) -> AppUser:
        with Session(self.engine) as db:
            found = service.find_user(db, email)
            assert found is not None
            db.expunge(found)
            return found


@pytest.fixture
def world(tmp_path: Path) -> Iterator[World]:
    made = World(tmp_path)
    yield made
    made.engine.dispose()


def signed_in(client: TestClient) -> bool:
    return client.get("/").status_code == 200


def csrf(client: TestClient) -> str:
    return re.search(r'name="csrf_token" value="([^"]+)"', client.get("/").text).group(1)  # type: ignore[union-attr]


# ---- who gets in (TC-SEC-11)


def test_the_sign_in_page_offers_microsoft_and_no_password(world: World) -> None:
    page = world.browser().get("/sign-in")
    assert 'href="/sign-in/microsoft"' in page.text and 'type="password"' not in page.text
    assert "csrf_token" not in page.text


def test_what_is_asked_of_microsoft(world: World) -> None:
    client = world.browser()
    world.sign_in(client)
    asked = world.microsoft.sent
    assert set(asked["scope"].split()) == {"openid", "profile", "email"}
    assert asked["redirect_uri"] == f"{BASE}{CALLBACK}" and asked["prompt"] == "select_account"
    assert asked["response_type"] == "code" and asked["code_challenge_method"] == "S256"
    exchanged = world.microsoft.posted[0]
    assert exchanged["client_assertion"] and "client_secret" not in exchanged  # the certificate, never a password


def test_a_person_in_people_gets_in_and_is_linked_once(world: World) -> None:
    client = world.browser()
    done = world.sign_in(client)
    assert done.status_code == 200 and 'http-equiv="refresh" content="0; url=/"' in done.text
    cookies = done.headers.get_list("set-cookie")
    session = next(c for c in cookies if c.startswith("__Host-po_session="))
    for part in ("HttpOnly", "Secure", "SameSite=strict", "Path=/"):
        assert part.lower() in session.lower()
    assert "domain=" not in session.lower()
    assert signed_in(client)
    assert world.person(BUYER).entra_oid == OID
    assert world.audits()[-2:] == ["microsoft_account_linked", "sign_in"]
    assert world.sign_in().status_code == 200 and world.audits().count("microsoft_account_linked") == 1


def test_after_the_link_only_the_object_id_counts(world: World) -> None:
    world.sign_in()
    renamed = world.browser()
    assert world.sign_in(renamed, preferred_username="new.name@example.com").status_code == 200
    reused = world.browser()  # someone else is later given the old address
    refused = world.sign_in(reused, oid=APP)
    assert refused.status_code == 403 and "not in this app" in refused.text and not signed_in(reused)
    assert world.person(BUYER).entra_oid == OID


@pytest.mark.parametrize("claims", [{"preferred_username": "stranger@example.com"}, {"preferred_username": ...}])
def test_a_valid_account_that_is_not_in_people_is_refused(world: World, claims: dict[str, Any]) -> None:
    client = world.browser()
    refused = world.sign_in(client, **claims)
    assert refused.status_code == 403 and "not in this app" in refused.text and not signed_in(client)
    assert world.audits()[-1] == "sign_in_refused_not_in_people"


def test_a_disabled_person_is_refused_and_not_linked(world: World) -> None:
    with Session(world.engine) as db:
        person = service.find_user(db, BUYER)
        assert person is not None
        service.disable(db, person)
    refused = world.sign_in()
    assert refused.status_code == 403 and "switched off" in refused.text
    assert world.person(BUYER).entra_oid is None


def test_disabling_someone_ends_their_session_at_once(world: World) -> None:
    client = world.browser()
    world.sign_in(client)
    with Session(world.engine) as db:
        person = service.find_user(db, BUYER)
        assert person is not None
        service.disable(db, person)
    assert not signed_in(client)


def test_an_admin_can_unlink_a_recreated_account(world: World) -> None:
    buyer_browser, admin_browser = world.browser(), world.browser()
    world.sign_in(buyer_browser)
    world.sign_in(admin_browser, oid=APP, preferred_username="boss@example.com")
    buyer = world.person(BUYER).id
    assert "Unlink Microsoft account" in admin_browser.get("/admin/users").text
    done = admin_browser.post(f"/admin/users/{buyer}/unlink", data={"csrf_token": csrf(admin_browser)}, headers=ORIGIN)
    assert done.status_code == 303 and world.person(BUYER).entra_oid is None
    assert not signed_in(buyer_browser) and world.audits()[-1] == "microsoft_account_unlinked"
    assert world.sign_in(oid=TENANT).status_code == 200  # the account made again, with a new id
    assert world.person(BUYER).entra_oid == TENANT


def test_unlinking_is_for_admins_and_the_server_only(world: World) -> None:
    client = world.browser()
    world.sign_in(client)
    buyer = world.person(BUYER).id
    form = {"csrf_token": csrf(client)}
    assert client.post(f"/admin/users/{buyer}/unlink", data=form, headers=ORIGIN).status_code == 403
    args = cli.build_parser().parse_args(["user", "unlink", BUYER])
    with Session(world.engine) as db:
        with pytest.raises(service.AuthError, match="passwords"):
            cli.run_user_command(db, args, microsoft=False)
        assert cli.run_user_command(db, args, microsoft=True) == 0
        with pytest.raises(service.AuthError, match="no Microsoft account"):
            cli.run_user_command(db, args, microsoft=True)
    assert world.person(BUYER).entra_oid is None and not signed_in(client)


@pytest.mark.parametrize(("claims", "audited"), [({"amr": ["pwd"]}, "no_mfa"), ({"acct": 1}, "guest")])
def test_a_genuine_token_that_breaks_a_rule_is_audited(world: World, claims: dict[str, Any], audited: str) -> None:
    client = world.browser()
    refused = world.sign_in(client, **claims)
    assert refused.status_code == 403 and not signed_in(client)
    assert world.audits()[-1] == f"sign_in_refused_{audited}"
    assert world.person(BUYER).entra_oid is None


# ---- the way back from Microsoft (TC-SEC-12)


def test_the_flow_cookie_is_locked_down_and_holds_nothing_readable(world: World) -> None:
    client = world.browser()
    gone = client.get("/sign-in/microsoft")
    cookie = gone.headers["set-cookie"]
    for part in ("__Host-po_entra=", "HttpOnly", "Secure", "SameSite=lax", "Path=/", "Max-Age=600"):
        assert part.lower() in cookie.lower()
    state = parse_qs(urlsplit(gone.headers["location"]).query)["state"][0]
    assert state not in cookie and "code_verifier" not in cookie


def refused_without_an_exchange(world: World, client: TestClient, params: dict[str, str]) -> str:
    before = (len(world.microsoft.posted), world.audits())
    answer = client.get(CALLBACK, params=params)
    assert answer.status_code == 403 and "__Host-po_session=" not in answer.headers.get("set-cookie", "")
    assert not signed_in(client)
    assert (len(world.microsoft.posted), world.audits()) == before  # nothing sent to Microsoft, nothing written
    return answer.text


def test_a_callback_without_this_browsers_own_sign_in_is_refused(world: World) -> None:
    state = world.start(world.browser())
    refused_without_an_exchange(world, world.browser(), {"code": "x", "state": state})  # no cookie at all
    other = world.browser()
    world.start(other)
    refused_without_an_exchange(world, other, {"code": "x", "state": state})  # another browser's state
    forged = world.browser()
    forged.cookies.set("__Host-po_entra", "forged")
    refused_without_an_exchange(world, forged, {"code": "x", "state": state})


@pytest.mark.parametrize("params", [{"code": "x", "state": "wrong"}, {"code": "x"}])
def test_a_wrong_or_missing_state_is_refused(world: World, params: dict[str, str]) -> None:
    client = world.browser()
    world.start(client)
    page = refused_without_an_exchange(world, client, params)
    assert "started somewhere else" in page  # our own check, ahead of MSAL's


def test_an_old_sign_in_is_refused(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    client = world.browser()
    state = world.start(client)
    monkeypatch.setattr(microsoft, "FLOW_SECONDS", -1)
    assert "took too long" in refused_without_an_exchange(world, client, {"code": "x", "state": state})


@pytest.mark.parametrize("extra", [{"error": "access_denied", "error_description": "their words"}, {}])
def test_an_error_from_microsoft_is_answered_in_our_words(world: World, extra: dict[str, str]) -> None:
    client = world.browser()
    state = world.start(client)
    page = refused_without_an_exchange(world, client, {"state": state, **extra})
    assert "did not complete" in page and "their words" not in page and "access_denied" not in page


def test_a_refused_exchange_and_an_unreachable_microsoft(world: World) -> None:
    world.microsoft.refuse = True
    refused = world.sign_in()
    assert refused.status_code == 403 and "made-up refusal" not in refused.text

    def down(url: str, **kwargs: Any) -> Answer:
        raise OSError("no network")

    world.app.state.microsoft = microsoft.Microsoft(
        world.app.state.secrets, TENANT, APP, f"{BASE}{CALLBACK}", http_client=world.microsoft
    )
    world.microsoft.get = down  # type: ignore[method-assign]
    answer = world.browser().get("/sign-in/microsoft")
    assert answer.status_code == 503 and "could not be reached" in answer.text


class Waiting:
    """Holds every call to one of the pretend Microsoft's two doors until told to go on."""

    def __init__(self, world: World, door: str) -> None:
        self.go, self.calls, real = threading.Event(), 0, getattr(world.microsoft, door)

        def held(url: str, *args: Any, **kwargs: Any) -> Answer:
            self.calls += 1
            assert self.go.wait(20)
            return real(url, *args, **kwargs)

        setattr(world.microsoft, door, held)

    def until(self, calls: int) -> None:
        for _ in range(1000):
            if self.calls >= calls:
                return
            time.sleep(0.01)
        raise AssertionError(f"{self.calls} of {calls} calls arrived")


def just_started(world: World) -> None:
    """The app after a restart: it has not read Microsoft's addresses yet."""
    world.app.state.microsoft = microsoft.Microsoft(
        world.app.state.secrets, TENANT, APP, f"{BASE}{CALLBACK}", http_client=world.microsoft
    )


def test_one_press_waits_for_a_silent_microsoft_and_the_others_are_answered_at_once(world: World) -> None:
    """DEF-063: presses queued behind a lock until they held every worker thread, and no page answered."""
    just_started(world)
    silent = Waiting(world, "get")
    first = threading.Thread(target=world.browser().get, args=("/sign-in/microsoft",))
    first.start()
    silent.until(1)
    others = [threading.Thread(target=world.browser().get, args=("/sign-in/microsoft",)) for _ in range(5)]
    for press in others:
        press.start()
    for press in others:
        press.join(5)
    stuck = sum(press.is_alive() for press in others)
    silent.go.set()
    for press in (first, *others):
        press.join(20)
    assert stuck == 0 and silent.calls == 1


def test_a_failure_to_reach_microsoft_is_remembered_for_a_while(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    just_started(world)
    calls, real = [], world.microsoft.get

    def down(url: str, **kwargs: Any) -> Answer:
        calls.append(url)
        raise OSError("no network")

    world.microsoft.get = down  # type: ignore[method-assign]
    for _ in range(5):
        answer = world.browser().get("/sign-in/microsoft")
        assert answer.status_code == 503 and "could not be reached" in answer.text
    assert len(calls) == 1
    world.microsoft.get = real  # type: ignore[method-assign]
    later = time.monotonic() + microsoft.REST_SECONDS + 1
    monkeypatch.setattr(microsoft.time, "monotonic", lambda: later)
    assert world.browser().get("/sign-in/microsoft").status_code == 303


def test_one_address_cannot_take_every_place_and_there_is_a_limit_in_all(world: World) -> None:
    """DEF-066: eight strangers' made-up codes kept 19 of 20 people from signing in."""

    def arrive(address: str) -> tuple[TestClient, str]:
        client = TestClient(world.app, base_url=BASE, follow_redirects=False, client=(address, 50000))
        return client, world.start(client)

    def give(visit: tuple[TestClient, str]) -> int:
        return visit[0].get(CALLBACK, params={"code": "made-up", "state": visit[1]}).status_code

    slow = Waiting(world, "post")
    taking = []
    for n in range(microsoft.AT_ONCE):  # as many as fit, from as few addresses as may hold them
        visit = arrive(f"198.51.100.{n // microsoft.AT_ONCE_EACH}")
        taking.append(threading.Thread(target=give, args=(visit,)))
        if n == microsoft.AT_ONCE_EACH - 1:  # the first address has all it may have
            stranger, person = arrive("198.51.100.0"), arrive("203.0.113.5")
            for thread in taking:
                thread.start()
            slow.until(microsoft.AT_ONCE_EACH)
            assert give(stranger) == 503 and slow.calls == microsoft.AT_ONCE_EACH
            real = threading.Thread(target=give, args=(person,))
            real.start()
            slow.until(microsoft.AT_ONCE_EACH + 1)  # someone else's exchange goes through
        elif n >= microsoft.AT_ONCE_EACH and n < microsoft.AT_ONCE - 1:
            taking[-1].start()
    slow.until(microsoft.AT_ONCE)
    assert give(arrive("192.0.2.7")) == 503 and slow.calls == microsoft.AT_ONCE  # full, whoever asks
    slow.go.set()
    for thread in (*taking[:-1], real):
        thread.join(20)
    assert not world.app.state.microsoft._under_way  # every place is given back


def test_no_code_state_or_token_is_logged_stored_or_shown(world: World, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    client = world.browser()
    world.microsoft.claims = {}
    state = world.start(client)
    page = client.get(CALLBACK, params={"code": "made-up-code", "state": state})
    failed = world.sign_in(nonce="wrong")  # MSAL's own error would quote the nonce
    with Session(world.engine) as db:
        stored = " ".join(
            str(tuple(row)) for t in ("audit_log", "session", "app_user")
            for row in db.execute(text(f"select * from {t}"))  # noqa: S608
        )  # fmt: skip
    ours = " ".join(r.getMessage() for r in caplog.records if not r.name.startswith("httpx"))  # the test's own client
    for secret in ("made-up-code", state, world.microsoft.id_token.split(".")[2]):
        assert secret not in ours and secret not in stored and secret not in page.text + failed.text
    assert failed.status_code == 403


# ---- no password route in production; local and pilot as before (TC-SEC-13)


def test_no_password_route_works_in_production(world: World) -> None:
    client = world.browser()
    assert client.post("/sign-in", data={"email": BUYER, "password": "x"}, headers=ORIGIN).status_code == 403
    world.sign_in(client, preferred_username="boss@example.com")
    form = {"csrf_token": csrf(client)}
    credentials = {**form, "email": BUYER, "password": "x"}
    assert client.post("/sign-in", data=credentials, headers=ORIGIN).status_code == 404
    assert client.get("/change-password").status_code == 404
    buyer = world.person(BUYER).id
    for action in ("reset", "unlock"):
        assert client.post(f"/admin/users/{buyer}/{action}", data=form, headers=ORIGIN).status_code == 404
    people = client.get("/admin/users").text
    assert "Reset password" not in people and "not signed in yet" in people and "Change password" not in people
    added = client.post("/admin/users/create", data={**form, "email": "new@example.com", "role": "buyer"},
                        headers=ORIGIN)  # fmt: skip
    assert added.status_code == 303
    new = world.person("new@example.com")
    assert (new.password_hash, new.must_change_password) == (service.NO_PASSWORD, False)


def test_signing_out_clears_the_production_cookie(world: World) -> None:
    client = world.browser()
    world.sign_in(client)
    out = client.post("/sign-out", data={"csrf_token": csrf(client)}, headers=ORIGIN)
    cookie = out.headers["set-cookie"]
    assert "__Host-po_session=" in cookie and "secure" in cookie.lower() and not signed_in(client)


def test_a_password_session_brought_from_the_pilot_does_not_count(world: World) -> None:
    with Session(world.engine) as db:
        person = service.find_user(db, BUYER)
        assert person is not None
        old = service.start_session(db, person, service.utcnow())
        db.commit()
    client = world.browser()
    client.cookies.set("__Host-po_session", old.token)
    assert not signed_in(client)


def test_the_commands_on_the_server_make_no_passwords(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    engine = upgrade(production(tmp_path, secrets_folder(tmp_path)))
    with Session(engine) as db:
        for words in (["create-admin", "boss@example.com"], ["create", "buyer@example.com"]):
            args = cli.build_parser().parse_args(["user", *words])
            assert cli.run_user_command(db, args, microsoft=True) == 0
        assert {u.password_hash for u in db.scalars(select(AppUser))} == {service.NO_PASSWORD}
        with pytest.raises(service.AuthError, match="no passwords"):
            cli.run_user_command(db, argparse.Namespace(user_command="reset-password"), microsoft=True)
    assert "Password:" not in capsys.readouterr().out
    engine.dispose()


@pytest.mark.parametrize("name", ["common", "organizations", "example.com", None])
def test_production_needs_a_real_tenant_id(tmp_path: Path, name: str | None) -> None:
    with pytest.raises(ConfigError, match="ENTRA_TENANT_ID"):
        Settings(profile="production", https=True, allowed_hosts=(NAME,), secrets_dir=tmp_path,
                 entra_tenant_id=name, entra_client_id=APP)  # fmt: skip


def test_production_needs_exactly_one_public_name_and_the_certificate(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="exactly one"):
        Settings(profile="production", https=True, allowed_hosts=(NAME, "other.example.test"), secrets_dir=tmp_path,
                 entra_tenant_id=TENANT, entra_client_id=APP)  # fmt: skip
    settings = production(tmp_path, secrets_folder(tmp_path, certificate=False))
    with pytest.raises(ConfigError, match="certificate"):
        create_app(settings, upgrade(settings))


@pytest.mark.parametrize("profile", ["local", "pilot"])
def test_local_and_pilot_sign_in_as_before(tmp_path: Path, profile: str) -> None:
    extra: dict[str, Any] = (
        {} if profile == "local"
        else {"https": True, "allowed_hosts": (NAME,), "secrets_dir": secrets_folder(tmp_path)}
    )  # fmt: skip
    settings = Settings(data_dir=tmp_path / "data", profile=profile, entra_tenant_id=TENANT, entra_client_id=APP,
                        **extra)  # fmt: skip
    engine = upgrade(settings)
    client = TestClient(create_app(settings, engine), base_url=BASE if extra else "http://127.0.0.1",
                        follow_redirects=False)  # fmt: skip
    page = client.get("/sign-in").text
    assert 'type="password"' in page and "Microsoft" not in page
    assert client.get("/sign-in/microsoft").status_code == 404
    assert client.get(CALLBACK).status_code == 404
    assert settings.session_cookie == "po_session"
    engine.dispose()


def test_the_migration_keeps_every_session_and_who_did_what(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    engine = make_engine(settings)
    command.upgrade(alembic_config(engine), "0015")
    with engine.begin() as conn:
        for sql in (
            "insert into app_user (id, created_at, email, password_hash, role, failed_attempts, must_change_password)"
            " values (1, '2026-01-01', 'boss@example.com', 'x', 'admin', 0, 0)",
            "insert into session (id, created_at, user_id, token_hash, stage, csrf_token, last_seen_at, expires_at)"
            " values (1, '2026-01-01', 1, 'h', 'full', 'c', '2026-01-01', '2026-01-01')",
            "insert into audit_log (id, created_at, user_id, action) values (1, '2026-01-01', 1, 'sign_in')",
        ):
            conn.execute(text(sql))
    command.upgrade(alembic_config(engine), "0016")
    with engine.connect() as conn:
        assert list(conn.execute(text("select user_id from audit_log"))) == [(1,)]
        assert list(conn.execute(text("select user_id, began from session"))) == [(1, "password")]
        assert list(conn.execute(text("select break_glass, entra_oid from app_user"))) == [(0, None)]
    engine.dispose()
