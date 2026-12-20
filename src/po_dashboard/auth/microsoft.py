"""Sign in with Microsoft: the code flow with PKCE, through MSAL (ARCHITECTURE §19.3, DEC-109). No web code here.

Nothing about a sign-in in progress is kept on the server: MSAL's flow (state, nonce, PKCE verifier) goes to the browser
in a cookie encrypted with a key made when the app starts, so a stranger cannot fill the server's memory. MSAL does not
check the ID token, so `entra.TokenCheck` does. No error from MSAL is passed on: its words can quote the token's claims.
"""

from __future__ import annotations

import hmac
import json
import threading
import time
import warnings
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import jwt
import msal  # type: ignore[import-untyped]
from cryptography.fernet import Fernet, InvalidToken

from po_dashboard.auth.entra import AUTHORITY, EntraRefused, Person, TokenCheck
from po_dashboard.secrets_store import Secrets

CERT_KEY, THUMBPRINT_KEY = "entra-certificate-pem", "entra-certificate-thumbprint"
CALLBACK_PATH = "/sign-in/microsoft/callback"
SCOPES = ["email"]  # MSAL adds `openid` and `profile` itself; `offline_access`, which it also adds, is left out
FLOW_SECONDS = 600
AT_ONCE = 8  # code exchanges with Microsoft at the same time, of the app's 40 worker threads
AT_ONCE_EACH = 2  # of those, from one address (an office shares one), so that a stranger cannot take them all (DEF-066)
TIMEOUT_SECONDS = 10
REST_SECONDS = 15  # after Microsoft could not be reached, everyone is told so at once for this long (DEF-063)

# MSAL would rather have the code sent by a form post. That would need a `SameSite=None` cookie; with PKCE, the code in
# the address is no use to anyone else, and the proxy keeps no log of addresses.
warnings.filterwarnings("ignore", message="response_mode='form_post' is recommended", category=UserWarning)


class _KeepsNoTokens(msal.TokenCache):  # type: ignore[misc]
    """The app uses the ID token once and wants no token after that."""

    def add(self, event: Any, **more: Any) -> None:
        return None


class Microsoft:
    def __init__(
        self, secrets: Secrets, tenant_id: str, client_id: str, redirect_uri: str, *,
        http_client: Any | None = None, keys: jwt.PyJWKClient | None = None,
    ) -> None:  # fmt: skip
        self.token_check = TokenCheck(tenant_id, client_id, keys=keys)
        self.redirect_uri = redirect_uri
        self._secrets, self._http = secrets, http_client
        self._app: Any | None = None
        self._lock = threading.Lock()
        self._try_again = 0.0  # not before this time (time.monotonic)
        self._under_way: Counter[str] = Counter()  # code exchanges now, by address
        self._counting = threading.Lock()
        self._box = Fernet(Fernet.generate_key())

    def has_certificate(self) -> bool:
        return bool(self._secrets.get(CERT_KEY) and self._secrets.get(THUMBPRINT_KEY))

    def _application(self) -> Any:
        """MSAL's client. Making it reads Microsoft's addresses, which can take its whole time limit when Microsoft does
        not answer. One visitor waits for that and nobody else does: waiting presses would hold every worker thread and
        stop the whole app, the emergency page included (DEF-063)."""
        if self._app is not None:
            return self._app
        if time.monotonic() < self._try_again:
            raise EntraRefused("unreachable")
        if not self._lock.acquire(blocking=False):
            raise EntraRefused("busy")
        try:
            if self._app is None:
                self._app = self._make_application()
            return self._app
        except Exception:
            self._try_again = time.monotonic() + REST_SECONDS
            raise EntraRefused("unreachable") from None
        finally:
            self._lock.release()

    def _make_application(self) -> Any:
        return msal.ConfidentialClientApplication(
            self.token_check.client_id,
            authority=f"{AUTHORITY}/{self.token_check.tenant_id}",
            client_credential={
                "private_key": self._secrets.get(CERT_KEY),
                "thumbprint": self._secrets.get(THUMBPRINT_KEY),
            },
            token_cache=_KeepsNoTokens(),
            exclude_scopes=["offline_access"],
            http_client=self._http,
            timeout=TIMEOUT_SECONDS,
        )

    @contextmanager
    def _a_place(self, address: str | None) -> Iterator[None]:
        """One of the places for a code exchange, or a refusal at once when they or this address's share are taken."""
        key = address or ""
        with self._counting:
            if self._under_way.total() >= AT_ONCE or self._under_way[key] >= AT_ONCE_EACH:
                raise EntraRefused("busy")
            self._under_way[key] += 1
        try:
            yield
        finally:
            with self._counting:
                self._under_way[key] -= 1
                if not self._under_way[key]:
                    del self._under_way[key]

    def begin(self) -> tuple[str, str]:
        """Microsoft's address to send the browser to, and the cookie that must come back with it."""
        try:
            flow = self._application().initiate_auth_code_flow(
                SCOPES, redirect_uri=self.redirect_uri, prompt="select_account"
            )
            url = flow.pop("auth_uri")
        except EntraRefused:
            raise
        except Exception:
            raise EntraRefused("unreachable") from None
        return str(url), self._box.encrypt(json.dumps(flow).encode()).decode()

    def finish(self, cookie: str | None, state: str, code: str, error: str, address: str | None = None) -> Person:
        """`address` is the visitor's, as the proxy saw it: one address may only have a few exchanges under way."""
        flow = self._flow(cookie)
        if not state or not hmac.compare_digest(state.encode(), str(flow.get("state")).encode()):
            raise EntraRefused("expired")
        if error or not code:
            raise EntraRefused("not_completed")
        with self._a_place(address):
            try:
                result = self._application().acquire_token_by_auth_code_flow(flow, {"code": code, "state": state})
                raw = result.get("id_token")
            except Exception:
                raise EntraRefused("not_completed") from None
        if not raw:
            raise EntraRefused("not_completed")
        return self.token_check.check(raw, nonce=str(flow.get("nonce", "")))

    def _flow(self, cookie: str | None) -> dict[str, Any]:
        try:
            flow = json.loads(self._box.decrypt((cookie or "").encode(), ttl=FLOW_SECONDS))
        except (InvalidToken, ValueError):
            raise EntraRefused("expired") from None
        if not isinstance(flow, dict):
            raise EntraRefused("expired")
        return flow
