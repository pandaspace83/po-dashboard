"""The app's own sign-in to Microsoft 365 (GL-4, ARCHITECTURE §18.5): client credentials with a certificate, through
Microsoft's MSAL library. No person signs in, so nothing lapses after 90 days. The tenant id and the app id are plain
settings (§18.4); the certificate's private key (PEM) is a secret, kept with its thumbprint so the two are replaced
together when the certificate is renewed. The only scope is `.default`, which is the `Mail.Read` the client's
administrator granted and scoped to one mailbox."""

from __future__ import annotations

from typing import Any

from po_dashboard.mail.graph import GraphError
from po_dashboard.secrets_store import Secrets

SCOPE = "https://graph.microsoft.com/.default"
CERT_KEY, THUMBPRINT_KEY = "graph-certificate-pem", "graph-certificate-thumbprint"


class GraphTokens:
    """Gives a current access token. MSAL caches it and renews it when it is near its end."""

    def __init__(self, secrets: Secrets, tenant_id: str | None, client_id: str | None, app: Any | None = None) -> None:
        self._secrets, self._tenant, self._client, self._app = secrets, tenant_id, client_id, app

    def _application(self) -> Any:
        if self._app is None:
            if not self._tenant or not self._client:
                raise GraphError("The Microsoft 365 tenant id and app id are not set.")
            key, thumbprint = self._secrets.get(CERT_KEY), self._secrets.get(THUMBPRINT_KEY)
            if not key or not thumbprint:
                raise GraphError("The Microsoft 365 app's certificate is not in the secrets folder.")
            import msal  # type: ignore[import-untyped]

            self._app = msal.ConfidentialClientApplication(
                self._client,
                authority=f"https://login.microsoftonline.com/{self._tenant}",
                client_credential={"private_key": key, "thumbprint": thumbprint},
            )
        return self._app

    def current(self) -> str:
        result = self._application().acquire_token_for_client(scopes=[SCOPE])
        token = result.get("access_token") if isinstance(result, dict) else None
        if not isinstance(token, str) or not token:
            raise GraphError(
                "Microsoft did not give the app a sign-in. Check the app registration and its certificate."
            )
        return token

    def renew(self) -> str:
        return self.current()  # acquire_token_for_client reuses the cache until near expiry; a 401 repeat then fails
