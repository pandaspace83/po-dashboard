"""Reading one Microsoft 365 mailbox through Microsoft Graph (GL-4, DEC-101 (4), ARCHITECTURE §18.5). Read-only: the
app holds `Mail.Read` only (scoped to the purchasing mailbox by the client's Exchange administrator), and this file
makes GET requests only, to one fixed host.

- **Position** is the folder's delta link plus any message ids found but not yet handed over. The delta query returns
  ids only; each message is then fetched whole as MIME (`/$value`), so intake, storage and dedupe stay as they are.
  If Graph no longer accepts the saved link (410, or a 400 on it) the last 14 days are read again and the scanner's
  dedupe (REQ-IN-05) absorbs the repeats.
- **Every address is built here from constants and the mailbox address in settings.** Nothing from a message decides a
  path. A next or delta link in an answer is followed only if it starts with this mailbox's own delta address.
- **Retries** for connect errors and timeouts, 429, 500, 502, 503 and 504, honouring `Retry-After`.
"""

from __future__ import annotations

import json
import random
import re
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote, unquote, urlsplit

import httpx

from po_dashboard.mail.gmail_auth import TIMEOUT
from po_dashboard.mail.source import FOLDERS, INBOX, MAX_MESSAGE_BYTES, SENT, FetchResult, Health, RawMessage, Skipped

HOST = "https://graph.microsoft.com"
API = HOST + "/v1.0"
WELL_KNOWN = {INBOX: "inbox", SENT: "sentitems"}
ID = re.compile(r"[0-9A-Za-z_=+/.-]{1,300}")
ADDRESS = re.compile(r"[^@\s/?#%\\]{1,64}@[A-Za-z0-9.-]{1,255}")
MAX_TRIES, BASE_DELAY, MAX_DELAY, MAX_RETRY_AFTER = 5, 1.0, 30.0, 60.0
BACKLOG_CAP = 500
FALLBACK_DAYS = 14  # the window re-read when Graph no longer accepts the saved position


class GraphError(Exception):
    """The mailbox could not be read. The message is fixed words, never mail text, a token or a Microsoft reply."""


class GraphSource:
    def __init__(
        self, mailbox: str, token: Callable[[], str], renew: Callable[[], str], *, since: datetime | None = None,
        http: httpx.Client | None = None, sleep: Callable[[float], None] = time.sleep,
        jitter: Callable[[], float] = random.random,
    ) -> None:  # fmt: skip
        if not ADDRESS.fullmatch(mailbox):
            raise GraphError("The mailbox address is not valid.")
        self._mailbox = mailbox.lower()
        self._token, self._renew, self._since = token, renew, since
        self._http = http or httpx.Client(timeout=TIMEOUT, follow_redirects=False)
        self._sleep, self._jitter = sleep, jitter

    def folders(self) -> tuple[str, ...]:
        return FOLDERS

    # ---------------------------------------------------------------- the one way out

    def _user(self) -> str:
        return f"{API}/users/{quote(self._mailbox, safe='')}"

    def _delta_url(self, folder: str) -> str:
        return f"{self._user()}/mailFolders/{WELL_KNOWN[folder]}/messages/delta"

    def _get(
        self, url: str, params: dict[str, str | int] | None = None, *, missing_ok: bool = False, raw: bool = False
    ) -> Any:
        """GET `url` (which must be under this mailbox), with the retries above. Returns decoded JSON, or the bytes
        if `raw`. A 404 or 410 raises _Gone only where the caller expects one."""
        if not url.startswith(self._user() + "/") and url != self._user():
            raise GraphError("Refused to call an address outside the mailbox.")
        renewed = False
        for attempt in range(MAX_TRIES):
            try:
                response = self._http.get(url, params=params, headers={"Authorization": f"Bearer {self._token()}"})
            except (httpx.ConnectError, httpx.TimeoutException):
                self._wait(attempt, None)
                continue
            except httpx.HTTPError:
                raise GraphError("Could not read the mailbox (the connection failed).") from None
            code = response.status_code
            if code == 200:
                if raw:
                    return response.content
                try:
                    body = response.json()
                except ValueError:
                    raise GraphError("Microsoft sent an answer that could not be read.") from None
                if not isinstance(body, dict):
                    raise GraphError("Microsoft sent an answer that could not be read.")
                return body
            if code == 401:
                if renewed:
                    raise GraphError(
                        "Microsoft no longer accepts the app's sign-in. Check the app registration and its certificate."
                    )
                renewed = True
                self._renew()
                continue
            if code in (429, 500, 502, 503, 504):
                self._wait(attempt, response.headers.get("Retry-After"))
                continue
            if code in (404, 410) and missing_ok:
                raise _Gone
            if code == 403:
                raise GraphError("Microsoft refused the request (403): the app may not read this mailbox.")
            raise GraphError(f"Microsoft refused the request (status {code}).")
        raise GraphError("Microsoft did not answer after several tries.")

    def _wait(self, attempt: int, retry_after: str | None) -> None:
        if attempt == MAX_TRIES - 1:
            return
        if retry_after and retry_after.strip().isdigit():
            delay = min(float(retry_after), MAX_RETRY_AFTER)
        else:
            delay = min(MAX_DELAY, BASE_DELAY * 2**attempt) * (0.5 + self._jitter() / 2)
        self._sleep(delay)

    # ---------------------------------------------------------------- the interface

    def fetch_new(self, folder: str, position: str | None, limit: int = 50) -> FetchResult:
        if folder not in WELL_KNOWN:
            raise ValueError(f"unknown folder {folder!r}")
        link, queued = self._read_position(folder, position)
        try:
            found, link = self._delta(folder, link)
        except _Gone:  # Graph forgot the position: read the recent window again; dedupe absorbs repeats
            found, link = self._delta(folder, None)
            queued = []
        queued = queued + [i for i in dict.fromkeys(found) if i not in set(queued)]
        ready, rest = queued[:limit], queued[limit:]
        messages: list[RawMessage] = []
        skipped: list[Skipped] = []
        for message_id in ready:
            try:
                raw = self._get(
                    f"{self._user()}/messages/{quote(message_id, safe='')}/$value", missing_ok=True, raw=True
                )
            except _Gone:
                skipped.append(Skipped(message_id, folder, "the message was removed before it was read"))
                continue
            if len(raw) > MAX_MESSAGE_BYTES:
                skipped.append(Skipped(message_id, folder, "larger than the 50 MB limit"))
                continue
            messages.append(RawMessage(message_id, folder, raw))
        return FetchResult(messages, json.dumps({"l": link, "q": rest}), skipped, more=bool(rest))

    def health(self) -> Health:
        try:
            self._get(f"{self._user()}/mailFolders/inbox", {"$select": "id"})
        except GraphError as problem:
            return Health(False, str(problem))
        return Health(True, "Readable.")

    # ---------------------------------------------------------------- pieces

    def _read_position(self, folder: str, position: str | None) -> tuple[str | None, list[str]]:
        try:
            value = json.loads(position or "")
        except ValueError:
            return None, []
        if not isinstance(value, dict):
            return None, []
        link, queued = value.get("l"), value.get("q")
        if not isinstance(link, str) or not link.startswith(self._delta_url(folder) + "?"):
            return None, []
        if not isinstance(queued, list) or not all(_clean(i) for i in queued):
            return None, []
        return link, list(queued)

    def _delta(self, folder: str, link: str | None) -> tuple[list[str], str]:
        """Ids of messages added since `link` (None: since the start date) and the new delta link."""
        base = self._delta_url(folder)
        params: dict[str, str | int] | None = None
        url = link
        if url is None:
            since = self._since or datetime.now(UTC) - timedelta(days=FALLBACK_DAYS)
            url = base
            params = {"$select": "id", "$filter": f"receivedDateTime ge {since.astimezone(UTC):%Y-%m-%dT%H:%M:%SZ}"}
        found: list[str] = []
        while True:
            page = self._get(url, params, missing_ok=link is not None)
            params = None
            for item in page.get("value", []):
                if isinstance(item, dict) and "@removed" not in item and _clean(item.get("id")):
                    found.append(item["id"])
            nxt, done = page.get("@odata.nextLink"), page.get("@odata.deltaLink")
            if (own := self._own_link(folder, done)) is not None:
                return found[-BACKLOG_CAP:], own
            if (own := self._own_link(folder, nxt)) is None:
                raise GraphError("Microsoft sent an answer that could not be followed.")
            url = own

    def _own_link(self, folder: str, link: object) -> str | None:
        """Microsoft's next or delta link, as this app's own address for the folder with Microsoft's query after it;
        None if it names any other place. Microsoft writes the same address its own way, for example
        /users/a@b.example/mailFolders('inbox')/messages/delta (DEF-070). Only the query is ever taken from it."""
        if not isinstance(link, str):
            return None
        try:
            parts = urlsplit(link)
        except ValueError:
            return None
        if f"{parts.scheme}://{parts.netloc}".lower() != HOST or not parts.query:
            return None
        path = re.sub(r"\('([^'/]+)'\)", r"/\1", unquote(parts.path)).lower()
        if path != f"/v1.0/users/{self._mailbox}/mailfolders/{WELL_KNOWN[folder]}/messages/delta":
            return None
        return f"{self._delta_url(folder)}?{parts.query}"


class _Gone(Exception):
    """Graph answered 404 or 410: the thing asked for is gone (a message, or a delta link it no longer keeps)."""


def _clean(value: object) -> bool:
    return isinstance(value, str) and ID.fullmatch(value) is not None


def check_one_mailbox(own: GraphSource, other: GraphSource) -> tuple[bool, str]:
    """The refusal test (DEC-101 (4)): the app must read its own mailbox and be refused another one. Not-readable
    only counts as a refusal when the own mailbox is readable, so a broken sign-in cannot pass for a safe scope."""
    mine = own.health()
    if not mine.ok:
        return False, f"The app cannot read its own mailbox, so the test proves nothing: {mine.detail}"
    if other.health().ok:
        return False, "FAIL: the app can read a second mailbox. Narrow its Exchange access policy before going live."
    return True, "Pass: the app reads its own mailbox and is refused the other one."
