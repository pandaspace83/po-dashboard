"""The Microsoft Graph provider (GL-4, DEC-101 (4)): the shared mail contract against a pretend Graph, plus read-only
proof, the one-mailbox address rule, retries, and the sign-in object. Nothing here reaches Microsoft."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

import httpx
import pytest

from mail_contract import MailSourceContract, message
from po_dashboard.mail.graph import API, GraphError, GraphSource
from po_dashboard.mail.graph_auth import GraphTokens
from po_dashboard.mail.source import INBOX, SENT, MailSource

TOKEN = "eyJ0eXAi.GRAPH-ACCESS-SECRET"
MAILBOX = "purchasing@client.example"
USER = f"/v1.0/users/{quote(MAILBOX, safe='')}"
FOLDER = {"inbox": INBOX, "sentitems": SENT}


class FakeGraph:
    def __init__(self) -> None:
        self.mail: dict[str, tuple[str, bytes]] = {}  # id -> (folder name, raw)
        self.log: list[tuple[str, str, str]] = []  # (folder name, id) in arrival order, as (folder, id, "")
        self.requests: list[httpx.Request] = []
        self.script: list[httpx.Response] = []
        self.link_gone = False
        self.page_size = 1000

    def put(self, folder: str, raw: bytes) -> str:
        message_id = f"AAMk{len(self.mail) + 1:04}="
        self.mail[message_id] = (folder, raw)
        self.log.append((folder, message_id, ""))
        return message_id

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.script:
            return self.script.pop(0)
        assert request.url.host == "graph.microsoft.com", request.url
        if request.headers.get("authorization") != f"Bearer {TOKEN}":
            return httpx.Response(401)
        path, query = request.url.raw_path.decode().split("?")[0], dict(request.url.params)
        if path == f"{USER}/mailFolders/inbox":
            return httpx.Response(200, json={"id": "inbox"})
        found = re.fullmatch(re.escape(USER) + r"/mailFolders/(inbox|sentitems)/messages/delta", path)
        if found:
            if self.link_gone and "$deltatoken" in query:
                return httpx.Response(410, json={"error": {"code": "syncStateNotFound"}})
            folder = FOLDER[found[1]]
            ids = [i for f, i, _ in self.log if f == folder]
            start = int(query.get("$skiptoken", query.get("$deltatoken", "0")))
            page = ids[start : start + self.page_size]
            # as Microsoft writes it (seen on a real tenant, 2026-12-30, DEF-070): not the address that was asked for
            base = f"{API}/users/{MAILBOX}/mailFolders('{found[1]}')/messages/delta"
            body: dict[str, object] = {"value": [{"id": i} for i in page]}
            if start + self.page_size < len(ids):
                body["@odata.nextLink"] = f"{base}?$skiptoken={start + self.page_size}"
            else:
                body["@odata.deltaLink"] = f"{base}?$deltatoken={len(ids)}"
            return httpx.Response(200, json=body)
        found = re.fullmatch(re.escape(USER) + r"/messages/([^/]+)/\$value", path)
        if found:
            from urllib.parse import unquote

            key = unquote(found[1])
            if key not in self.mail:
                return httpx.Response(404)
            return httpx.Response(200, content=self.mail[key][1])
        return httpx.Response(404)


def source_for(fake: FakeGraph, **kwargs) -> GraphSource:  # noqa: ANN003
    http = httpx.Client(transport=httpx.MockTransport(fake.handle))
    return GraphSource(MAILBOX, lambda: TOKEN, lambda: TOKEN, http=http, sleep=lambda _s: None, **kwargs)


class TestGraphSource(MailSourceContract):
    fakes: dict[int, FakeGraph] = {}

    def make(self, tmp_path: Path) -> MailSource:
        fake = FakeGraph()
        source = source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC))
        self.fakes[id(source)] = fake
        return source

    def add(self, source: MailSource, folder: str, raw: bytes) -> None:
        self.fakes[id(source)].put(folder, raw)

    def break_it(self, source: MailSource) -> None:
        self.fakes[id(source)].script = [httpx.Response(401), httpx.Response(401)]

    def snapshot(self, source: MailSource) -> object:
        fake = self.fakes[id(source)]
        return (sorted(fake.mail), [r.method for r in fake.requests if r.method != "GET"])


def test_every_request_is_a_get_to_graph_under_the_one_mailbox() -> None:
    fake = FakeGraph()
    source = source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC))
    fake.put(INBOX, message(1))
    fake.put(SENT, message(2))
    for folder in (INBOX, SENT):
        source.fetch_new(folder, None)
    source.health()
    assert fake.requests
    for request in fake.requests:
        assert request.method == "GET" and request.url.host == "graph.microsoft.com"
        raw = request.url.raw_path.decode()
        assert raw.startswith(USER + "/") or raw == USER


def test_the_first_read_asks_for_ids_only_since_the_start_date() -> None:
    fake = FakeGraph()
    source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC)).fetch_new(INBOX, None)
    query = dict(fake.requests[0].url.params)
    assert query["$select"] == "id" and query["$filter"] == "receivedDateTime ge 2026-01-01T00:00:00Z"


def test_a_mailbox_address_that_could_change_the_path_is_refused() -> None:
    for bad in ("../me@x.example", "a@b.example/messages", "a b@x.example", "a@b.example?x=1", "nobody", ""):
        with pytest.raises(GraphError):
            GraphSource(bad, lambda: TOKEN, lambda: TOKEN)


def test_a_position_pointing_elsewhere_is_not_followed() -> None:
    fake = FakeGraph()
    source = source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC))
    fake.put(INBOX, message(1))
    evil = '{"l": "https://evil.example/v1.0/users/x/mailFolders/inbox/messages/delta?$deltatoken=1", "q": []}'
    result = source.fetch_new(INBOX, evil)
    assert [m.raw for m in result.messages] == [message(1)]
    assert all(r.url.host == "graph.microsoft.com" for r in fake.requests)


def test_a_next_link_to_another_address_is_refused() -> None:
    fake = FakeGraph()
    fake.script = [httpx.Response(200, json={"value": [], "@odata.nextLink": "https://evil.example/steal"})]
    with pytest.raises(GraphError):
        source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC)).fetch_new(INBOX, None)
    assert len(fake.requests) == 1


@pytest.mark.parametrize("path", [
    f"users/{MAILBOX}/mailFolders('inbox')", f"users/{quote(MAILBOX, safe='')}/mailFolders/inbox",
    f"users('{MAILBOX}')/mailfolders('inbox')", f"users/{MAILBOX.title()}/mailFolders('Inbox')",
])  # fmt: skip
def test_microsofts_ways_of_writing_the_same_link_are_followed_at_our_own_address(path: str) -> None:
    fake = FakeGraph()
    link = f"{API}/{path}/messages/delta?$deltatoken=Ab%2Bc_1"
    fake.script = [httpx.Response(200, json={"value": [], "@odata.deltaLink": link})]
    source = source_for(fake)
    position = source.fetch_new(INBOX, None).position
    fake.script = [httpx.Response(200, json={"value": [], "@odata.deltaLink": link})]
    source.fetch_new(INBOX, position)
    assert fake.requests[-1].url.raw_path.decode() == f"{USER}/mailFolders/inbox/messages/delta?$deltatoken=Ab%2Bc_1"


@pytest.mark.parametrize("link", [
    f"{API}/users/someone.else@client.example/mailFolders('inbox')/messages/delta?$deltatoken=1",
    f"{API}/users/{MAILBOX}/mailFolders('sentitems')/messages/delta?$deltatoken=1",
    f"{API}/users/{MAILBOX}/mailFolders('inbox')/../../messages/delta?$deltatoken=1",
    f"{API}/users/{MAILBOX}/mailFolders('inbox')/messages/delta",
    f"https://graph.microsoft.com@evil.example/v1.0/users/{MAILBOX}/mailFolders('inbox')/messages/delta?$deltatoken=1",
    f"http://graph.microsoft.com/v1.0/users/{MAILBOX}/mailFolders('inbox')/messages/delta?$deltatoken=1",
    "https://[bad/v1.0?x=1",
])  # fmt: skip
def test_a_link_to_any_other_place_is_refused(link: str) -> None:
    fake = FakeGraph()
    fake.script = [httpx.Response(200, json={"value": [], "@odata.deltaLink": link})]
    with pytest.raises(GraphError, match="could not be followed"):
        source_for(fake).fetch_new(INBOX, None)
    assert len(fake.requests) == 1


def test_many_pages_are_followed() -> None:
    fake = FakeGraph()
    fake.page_size = 2
    source = source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC))
    for n in range(1, 6):
        fake.put(INBOX, message(n))
    assert len(source.fetch_new(INBOX, None, limit=10).messages) == 5


def test_a_delta_link_graph_forgets_means_read_the_window_again() -> None:
    fake = FakeGraph()
    source = source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC))
    fake.put(INBOX, message(1))
    position = source.fetch_new(INBOX, None).position
    fake.link_gone = True
    assert [m.raw for m in source.fetch_new(INBOX, position).messages] == [message(1)]


def test_removed_items_in_the_delta_are_skipped() -> None:
    fake = FakeGraph()
    link = f"{API}/users/{quote(MAILBOX, safe='')}/mailFolders/inbox/messages/delta?$deltatoken=0"
    page = {"value": [{"id": "AAMk9=", "@removed": {"reason": "deleted"}}], "@odata.deltaLink": link}
    fake.script = [httpx.Response(200, json=page)]
    result = source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC)).fetch_new(INBOX, None)
    assert result.messages == [] and len(fake.requests) == 1


def test_a_message_deleted_after_listing_is_skipped_not_fatal() -> None:
    fake = FakeGraph()
    source = source_for(fake, since=datetime(2026, 1, 1, tzinfo=UTC))
    gone = fake.put(INBOX, message(1))
    fake.put(INBOX, message(2))
    del fake.mail[gone]
    result = source.fetch_new(INBOX, None)
    assert [m.raw for m in result.messages] == [message(2)] and len(result.skipped) == 1


def test_throttling_waits_for_retry_after_then_succeeds() -> None:
    fake = FakeGraph()
    waits: list[float] = []
    fake.script = [httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(503)]
    http = httpx.Client(transport=httpx.MockTransport(fake.handle))
    source = GraphSource(MAILBOX, lambda: TOKEN, lambda: TOKEN, http=http, sleep=waits.append, jitter=lambda: 0.0)
    assert source.health().ok and waits[0] == 7.0 and len(waits) == 2


def test_a_refusal_of_the_mailbox_says_so_in_fixed_words() -> None:
    fake = FakeGraph()
    fake.script = [httpx.Response(403, json={"error": {"message": "secret detail " + TOKEN}})]
    health = source_for(fake).health()
    assert not health.ok and TOKEN not in health.detail and "secret detail" not in health.detail


def test_a_401_gets_one_new_token_then_gives_up_in_fixed_words() -> None:
    fake = FakeGraph()
    renewed: list[int] = []
    fake.script = [httpx.Response(401), httpx.Response(401)]
    http = httpx.Client(transport=httpx.MockTransport(fake.handle))
    source = GraphSource(MAILBOX, lambda: TOKEN, lambda: renewed.append(1) or TOKEN, http=http, sleep=lambda _s: None)
    assert not source.health().ok and renewed == [1]


class FakeApp:
    def __init__(self, result: dict[str, object]) -> None:
        self.result, self.scopes = result, None

    def acquire_token_for_client(self, scopes: list[str]) -> dict[str, object]:
        self.scopes = scopes
        return self.result


def test_the_sign_in_asks_for_the_default_scope_and_never_repeats_microsofts_error_text() -> None:
    app = FakeApp({"access_token": TOKEN})
    assert GraphTokens({}, "tenant", "app", app).current() == TOKEN  # type: ignore[arg-type]
    assert app.scopes == ["https://graph.microsoft.com/.default"]
    with pytest.raises(GraphError) as caught:
        GraphTokens({}, "t", "a", FakeApp({"error_description": "AADSTS700027 secret-thumbprint"})).current()  # type: ignore[arg-type]
    assert "AADSTS" not in str(caught.value) and "secret" not in str(caught.value)


def test_missing_secrets_are_reported_without_naming_values() -> None:
    class Empty:
        def get(self, name: str) -> str | None:
            return None

    with pytest.raises(GraphError, match="certificate"):
        GraphTokens(Empty(), "tenant", "app").current()  # type: ignore[arg-type]
    with pytest.raises(GraphError, match="tenant id and app id"):
        GraphTokens(Empty(), None, "app").current()  # type: ignore[arg-type]


def test_the_tenant_and_app_ids_are_plain_settings_that_cannot_change_the_sign_in_address() -> None:
    from po_dashboard.config import ConfigError, Settings

    assert Settings(graph_tenant_id="contoso.onmicrosoft.com", graph_client_id="1b2c-3d4e").graph_client_id
    for bad in ("evil.example/x", "a b", "../common", "x?y"):
        with pytest.raises(ConfigError):
            Settings(graph_tenant_id=bad)


def test_the_scanner_reads_secrets_from_the_store_the_profile_calls_for(tmp_path: Path) -> None:
    from po_dashboard.config import Settings
    from po_dashboard.db.mail import Mailbox
    from po_dashboard.mail import open_source
    from po_dashboard.secrets_store import FileSecrets

    secrets = tmp_path / "secrets"
    secrets.mkdir()
    settings = Settings(profile="pilot", https=True, secrets_dir=secrets, allowed_hosts=("po.client.example",),
                        graph_tenant_id="tenant", graph_client_id="app")  # fmt: skip
    source = open_source(Mailbox(address=MAILBOX, provider="graph"), settings=settings)
    assert isinstance(source, GraphSource)
    tokens = source._token.__self__  # type: ignore[attr-defined]
    assert isinstance(tokens._secrets, FileSecrets) and (tokens._tenant, tokens._client) == ("tenant", "app")


def _two_mailboxes(readable: set[str]) -> tuple[GraphSource, GraphSource]:
    def handle(request: httpx.Request) -> httpx.Response:
        who = request.url.raw_path.decode().split("/")[3]
        return httpx.Response(200 if who in readable else 403, json={"id": "inbox"})

    http = httpx.Client(transport=httpx.MockTransport(handle))

    def make(address: str) -> GraphSource:
        return GraphSource(address, lambda: TOKEN, lambda: TOKEN, http=http, sleep=lambda _s: None)

    return make(MAILBOX), make("someone.else@client.example")


def test_the_refusal_test_passes_only_when_the_other_mailbox_is_refused() -> None:
    from po_dashboard.mail.graph import check_one_mailbox

    own = quote(MAILBOX, safe="")
    assert check_one_mailbox(*_two_mailboxes({own}))[0]
    ok, words = check_one_mailbox(*_two_mailboxes({own, quote("someone.else@client.example", safe="")}))
    assert not ok and "FAIL" in words


def test_the_refusal_test_does_not_pass_when_the_app_cannot_read_its_own_mailbox() -> None:
    from po_dashboard.mail.graph import check_one_mailbox

    ok, words = check_one_mailbox(*_two_mailboxes(set()))
    assert not ok and "proves nothing" in words


def test_connect_graph_records_one_mailbox_and_refuses_a_second(tmp_path: Path) -> None:
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from po_dashboard.config import Settings
    from po_dashboard.db.mail import Mailbox
    from po_dashboard.db.migrate import upgrade
    from po_dashboard.mail.graph import GraphError
    from po_dashboard.mail.graph_connect import connect_graph

    engine = upgrade(Settings(data_dir=tmp_path))
    with Session(engine) as db:
        box = connect_graph(db, " Purchasing@Client.example ", days=3)
        assert (box.address, box.provider, box.state) == ("purchasing@client.example", "graph", "connected")
        assert box.read_since is not None
        again = connect_graph(db, "purchasing@client.example")  # the same address again is fine
        assert again.id == box.id
        from po_dashboard.db.models import AuditLog

        rows = db.scalars(select(AuditLog).where(AuditLog.action == "mailbox.connect")).all()
        assert [r.object for r in rows] == ["purchasing@client.example"] * 2  # each connect is audited
        assert all(r.user_id is None and '"graph"' in (r.after or "") for r in rows)
        with pytest.raises(GraphError, match="already connected"):
            connect_graph(db, "someone.else@client.example")
        with pytest.raises(GraphError, match="not valid"):
            connect_graph(db, "not an address")
        with pytest.raises(GraphError, match="between 0 and 365"):
            connect_graph(db, "purchasing@client.example", days=366)
        assert len(db.scalars(select(Mailbox)).all()) == 1
    engine.dispose()
