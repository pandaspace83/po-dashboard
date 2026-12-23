"""Stand-ins for scripts/azure_backup_check.sh (TC-OPS-27, ARCHITECTURE 19.5). Runs in the app's own image, on the
check's test network, which has no way out. Nothing here touches Azure.

`serve`: Azure's metadata service, at its own address (169.254.169.254, port 80). Like Azure, it hands out the server's
token only to a request with the `Metadata: true` header, in the shape Microsoft's library reads, and writes one line
per answer to its log. Azurite checks a token's issuer, audience and expiry but not its signature, so this one is
unsigned: it opens nothing outside the test network.

`storage METHOD PATH`: one request to the storage emulator with such a token, for what the check does as the client's
administrator: making the container (as backup.bicep does) and damaging the repository. Prints the status code.
"""

from __future__ import annotations

import base64
import json
import ssl
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

TENANT = "00000000-0000-4000-8000-000000000000"  # made up
TOKEN_PATH = "/metadata/identity/oauth2/token"  # noqa: S105 - an address, not a secret


def _part(value: dict[str, object]) -> str:
    return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()


def token(resource: str) -> dict[str, str]:
    now = int(time.time())
    claims = {"iss": f"https://sts.windows.net/{TENANT}/", "aud": resource, "iat": now, "nbf": now, "exp": now + 3600,
              "oid": "00000000-0000-4000-8000-0000000000aa", "tid": TENANT}  # fmt: skip
    jwt = f"{_part({'alg': 'RS256', 'typ': 'JWT'})}.{_part(claims)}.dW5zaWduZWQ"
    return {"access_token": jwt, "expires_in": "3600", "expires_on": str(now + 3600), "not_before": str(now),
            "resource": resource, "token_type": "Bearer"}  # fmt: skip


class MetadataService(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - the name http.server calls
        asked = urlsplit(self.path)
        resource = parse_qs(asked.query).get("resource", [""])[0]
        if self.headers.get("Metadata") != "true" or asked.path != TOKEN_PATH or not resource:
            self._answer(400, {"error": "invalid_request"})
            return
        self._answer(200, token(resource))

    def _answer(self, code: int, body: dict[str, str]) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - http.server's own name
        resource = parse_qs(urlsplit(self.path).query).get("resource", ["-"])[0]
        print(f"answered {args[1]} to {self.client_address[0]} for {resource}", flush=True)


def storage(method: str, path: str, account: str, bundle: str) -> int:
    request = urllib.request.Request(  # noqa: S310 - a fixed https address on the test network
        f"https://{account}.blob.core.windows.net{path}",
        method=method,
        headers={"Authorization": f"Bearer {token('https://storage.azure.com')['access_token']}",
                 "x-ms-version": "2021-08-06"},  # fmt: skip
    )
    try:
        with urllib.request.urlopen(request, context=ssl.create_default_context(cafile=bundle), timeout=10) as answer:  # noqa: S310
            return int(answer.status)
    except urllib.error.HTTPError as refused:
        return int(refused.code)


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        HTTPServer(("0.0.0.0", 80), MetadataService).serve_forever()  # noqa: S104 - its own address on the test network
    elif len(sys.argv) == 6 and sys.argv[1] == "storage":
        print(storage(*sys.argv[2:6]))
    else:
        sys.exit("usage: azure_standin.py serve | storage METHOD PATH ACCOUNT CA-BUNDLE")
