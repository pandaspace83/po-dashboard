"""The app as the cloud server runs it (the `production` profile, the real image), with one thing swapped: Microsoft.
Run inside the app's container by scripts/cloud_world.py for the browser cases TC-SIGN-12 to 15. The token check, MSAL
and the sign-in routes are the app's own; only the network call to Microsoft and its signing key are made up here.

The pretend Microsoft that Chrome visits puts what this side needs into the `code` it sends back (the nonce, the PKCE
challenge and the claims of the token), so the two need no line between them."""

from __future__ import annotations

import base64
import hashlib
import json
import time
import warnings
from typing import Any

import jwt
import uvicorn
from cryptography.hazmat.primitives.asymmetric import rsa

from po_dashboard.auth import microsoft
from po_dashboard.config import Settings
from po_dashboard.db.migrate import upgrade
from po_dashboard.ops import logs
from po_dashboard.web import create_app

SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class Keys(jwt.PyJWKClient):
    """Microsoft's key address, answered from memory; PyJWT still chooses the key itself."""

    def fetch_data(self) -> Any:
        public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(SIGNING_KEY.public_key()))
        answer = {"keys": [{**public, "kid": "pretend", "use": "sig", "alg": "RS256"}]}
        if self.jwk_set_cache is None:
            raise RuntimeError("PyJWT kept no key cache")
        self.jwk_set_cache.put(answer)
        self._last_successful_fetch = time.monotonic()
        return answer


class Answer:
    def __init__(self, body: dict[str, Any], status: int = 200) -> None:
        self.status_code, self.text = status, json.dumps(body)
        self.headers: dict[str, str] = {}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError("the pretend Microsoft refused")


class PretendMicrosoft:
    """MSAL's HTTP client: the tenant's discovery document and its token endpoint."""

    def __init__(self, tenant: str, client: str) -> None:
        self.base, self.client = f"https://login.microsoftonline.com/{tenant}", client
        self.tenant = tenant

    def get(self, url: str, **kwargs: Any) -> Answer:
        if not url.startswith("https://login.microsoftonline.com/"):
            raise RuntimeError("only Microsoft's address is answered")
        return Answer({"authorization_endpoint": f"{self.base}/oauth2/v2.0/authorize",
                       "token_endpoint": f"{self.base}/oauth2/v2.0/token", "issuer": f"{self.base}/v2.0"})  # fmt: skip

    def post(self, url: str, data: dict[str, Any] | None = None, **kwargs: Any) -> Answer:
        sent = dict(data or {})
        code = json.loads(base64.urlsafe_b64decode(sent["code"]))
        challenge = base64.urlsafe_b64encode(hashlib.sha256(sent["code_verifier"].encode()).digest()).rstrip(b"=")
        if challenge.decode() != code["challenge"] or not sent.get("client_assertion"):
            return Answer({"error": "invalid_grant"}, 400)
        now = int(time.time())
        claims = {"iss": f"{self.base}/v2.0", "tid": self.tenant, "aud": self.client, "iat": now, "nbf": now,
                  "exp": now + 3600, "nonce": code["nonce"], "amr": ["pwd", "mfa"], "acct": 0}  # fmt: skip
        claims.update(code["claims"])
        claims = {name: value for name, value in claims.items() if value is not None}
        token = jwt.encode(claims, SIGNING_KEY, algorithm="RS256", headers={"kid": "pretend"})
        return Answer({"access_token": "made-up", "id_token": token, "token_type": "Bearer", "expires_in": 3600})

    def close(self) -> None:
        return None


def main() -> None:
    warnings.filterwarnings("ignore", category=UserWarning)
    settings = Settings.from_env()
    engine = upgrade(settings)
    logs.configure(settings.data_dir)
    app = create_app(settings, engine)
    tenant, client = str(settings.entra_tenant_id), str(settings.entra_client_id)
    app.state.microsoft = microsoft.Microsoft(
        app.state.secrets, tenant, client, f"https://{settings.public_names[0]}{microsoft.CALLBACK_PATH}",
        http_client=PretendMicrosoft(tenant, client),
        keys=Keys(f"https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys"),
    )  # fmt: skip
    uvicorn.run(app, host=settings.host, port=settings.port, access_log=False, log_config=None)  # as `serve` does


if __name__ == "__main__":
    main()
