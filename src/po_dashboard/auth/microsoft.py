"""Sign in with Microsoft: the code flow with PKCE, through MSAL (ARCHITECTURE §19.3, DEC-109). No web code here.

Nothing about a sign-in in progress is kept on the server: MSAL's flow (state, nonce, PKCE verifier) goes to the browser
in a cookie encrypted with a key made when the app starts, so a stranger cannot fill the server's memory. MSAL does not
check the ID token, so `entra.TokenCheck` does. No error from MSAL is passed on: its words can quote the token's claims.
"""

from __future__ import annotations

import hmac
import json
import threading
import warnings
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
AT_ONCE = 4  # code exchanges with Microsoft at the same time
TIMEOUT_SECONDS = 10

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
        self._exchanges = threading.BoundedSemaphore(AT_ONCE)
        self._box = Fernet(Fernet.generate_key())

    def has_certificate(self) -> bool:
        return bool(self._secrets.get(CERT_KEY) and self._secrets.get(THUMBPRINT_KEY))

    def _application(self) -> Any:
        with self._lock:
            if self._app is None:
                self._app = msal.ConfidentialClientApplication(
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
            return self._app

    def begin(self) -> tuple[str, str]:
        """Microsoft's address to send the browser to, and the cookie that must come back with it."""
        try:
            flow = self._application().initiate_auth_code_flow(
                SCOPES, redirect_uri=self.redirect_uri, prompt="select_account"
            )
            url = flow.pop("auth_uri")
        except Exception:
            raise EntraRefused("unreachable") from None
        return str(url), self._box.encrypt(json.dumps(flow).encode()).decode()

    def finish(self, cookie: str | None, state: str, code: str, error: str) -> Person:
        flow = self._flow(cookie)
        if not state or not hmac.compare_digest(state.encode(), str(flow.get("state")).encode()):
            raise EntraRefused("expired")
        if error or not code:
            raise EntraRefused("not_completed")
        if not self._exchanges.acquire(blocking=False):
            raise EntraRefused("busy")
        try:
            result = self._application().acquire_token_by_auth_code_flow(flow, {"code": code, "state": state})
            raw = result.get("id_token")
        except Exception:
            raise EntraRefused("not_completed") from None
        finally:
            self._exchanges.release()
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
