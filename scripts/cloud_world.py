"""The cloud server's sign-in on this Mac, for the browser run (TC-SIGN-12 to 15): the app's image and Caddy's image,
sharing one network as on the server, and a pretend Microsoft that Chrome reaches under Microsoft's own name.

Differences from the server, on purpose: Caddy's certificate is from its own made-up authority, not Let's Encrypt;
Microsoft is pretend (scripts/cloud_app.py); there is no reader container; port 443 is on 127.0.0.1 only. Needs Docker
running and port 443 free. Made-up people and keys; everything is removed at the end."""

from __future__ import annotations

import base64
import datetime as dt
import json
import os
import secrets
import shutil
import ssl
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from playwright.sync_api import Playwright

from po_dashboard.auth import breakglass, microsoft

ROOT = Path(__file__).resolve().parent.parent
NAME = "app.example.test"
BASE = f"https://{NAME}"
TENANT, CLIENT = "11111111-2222-3333-4444-555555555555", "66666666-7777-8888-9999-aaaaaaaaaaaa"
ADMIN = {"oid": "aaaaaaaa-0000-0000-0000-000000000001", "preferred_username": "boss@example.com"}
BUYER = {"oid": "bbbbbbbb-0000-0000-0000-000000000002", "preferred_username": "buyer@example.com"}
FORGED = "203.0.113.9"


def docker(*args: str, data: str | None = None) -> str:
    done = subprocess.run(["docker", *args], input=data, capture_output=True, text=True, cwd=ROOT)
    if done.returncode:
        raise RuntimeError(f"docker {args[0]} failed: {done.stderr.strip().splitlines()[-1:]}")
    return done.stdout.strip()


def self_signed(name: str) -> tuple[bytes, bytes]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    who = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = dt.datetime.now(dt.UTC)
    cert = (x509.CertificateBuilder().subject_name(who).issuer_name(who).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - dt.timedelta(minutes=5))
            .not_valid_after(now + dt.timedelta(days=1)).sign(key, hashes.SHA256()))  # fmt: skip
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    return pem, cert.public_bytes(serialization.Encoding.PEM)


class Authorize(BaseHTTPRequestHandler):
    """Microsoft's authorize page: sends the browser straight back, signed in as whoever the case chose."""

    def do_GET(self) -> None:
        world: CloudWorld = self.server.world  # type: ignore[attr-defined]
        asked = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        if "state" not in asked:
            self.send_error(404)
            return
        world.asked = asked
        answer = {"state": asked["state"]}
        if world.cancel:
            answer["error"] = "access_denied"
        else:
            code = {"nonce": asked["nonce"], "challenge": asked["code_challenge"], "claims": world.claims}
            answer["code"] = base64.urlsafe_b64encode(json.dumps(code).encode()).decode()
        self.send_response(302)
        self.send_header("Location", f"{asked['redirect_uri']}?{urlencode(answer)}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        pass


class CloudWorld:
    def __init__(self, playwright: Playwright, headed: bool = False) -> None:
        self.claims: dict[str, Any] = {}  # what the next token says, over the normal claims
        self.cancel = False  # the person presses Cancel on Microsoft's page
        self.asked: dict[str, str] = {}  # what the app's sign-in address asked Microsoft for
        self.code_secret = base64.b32encode(secrets.token_bytes(20)).decode()
        self.tag = f"po-cloud-{os.getpid()}"
        self.work = Path(tempfile.mkdtemp(prefix="po-cloud-"))
        self.server: ThreadingHTTPServer | None = None
        self.browser: Any = None
        try:
            self._start(playwright, headed)
        except BaseException:
            self.stop()
            raise

    def _start(self, playwright: Playwright, headed: bool) -> None:
        app_image, caddy_image = "po-dashboard:cloud-proof", "po-dashboard-caddy:cloud-proof"
        docker("build", "-q", "-t", app_image, ".")
        docker("build", "-q", "-t", caddy_image, "deploy/caddy")
        key, cert = self_signed("PO Dashboard sign-in")
        files = {microsoft.CERT_KEY: key.decode() + cert.decode(), microsoft.THUMBPRINT_KEY: "AB" * 20,
                 breakglass.SECRET_NAME: self.code_secret}  # fmt: skip
        volume = f"{self.tag}-secrets:/s"
        for name, value in files.items():
            write = f"cat > /s/{name} && chown 10001:10001 /s/{name} && chmod 0400 /s/{name}"
            helper = ("run", "--rm", "-i", "-u", "0", "--entrypoint", "sh", "-v", volume, app_image)
            docker(*helper, "-c", write, data=value)
        env = {"PO_DASHBOARD_PROFILE": "production", "PO_DASHBOARD_HTTPS": "1",
               "PO_DASHBOARD_SECRETS_DIR": "/run/secrets",
               "PO_DASHBOARD_ALLOWED_HOSTS": NAME, "PO_DASHBOARD_PROVIDER": "ollama",
               "PO_DASHBOARD_APPROVED_PROVIDERS": "ollama", "PO_DASHBOARD_ENTRA_TENANT_ID": TENANT,
               "PO_DASHBOARD_ENTRA_CLIENT_ID": CLIENT}  # fmt: skip
        flags = ["--read-only", "--tmpfs", "/tmp", "--cap-drop", "ALL", "--security-opt",  # noqa: S108 - the container's
                 "no-new-privileges:true"]  # fmt: skip
        docker("run", "-d", "--name", f"{self.tag}-app", *flags, "-p", "127.0.0.1:443:443",
               "--sysctl", "net.ipv4.ip_unprivileged_port_start=443", "-v", f"{self.tag}-data:/data",
               "-v", f"{self.tag}-secrets:/run/secrets:ro",
               "-v", f"{ROOT}/scripts/cloud_app.py:/harness/cloud_app.py:ro",
               *[part for name, value in env.items() for part in ("-e", f"{name}={value}")],
               "--entrypoint", "python", app_image, "/harness/cloud_app.py")  # fmt: skip
        tls = self.work / "tls.caddy"
        tls.write_text("tls internal\n")
        self.work.chmod(0o755)
        tls.chmod(0o644)
        shared = f"container:{self.tag}-app"
        docker("run", "-d", "--name", f"{self.tag}-caddy", "--network", shared, "--user", "10002:10002",
               *flags, "--tmpfs", "/data:uid=10002,gid=10002,mode=0700", "-v", f"{tls}:/etc/caddy/tls.caddy:ro",
               "-e", f"PO_DASHBOARD_PUBLIC_NAME={NAME}", caddy_image)  # fmt: skip
        self._wait()
        docker("exec", f"{self.tag}-app", "po-dashboard", "user", "create-admin", ADMIN["preferred_username"])

        ms_key, ms_cert = self_signed("login.microsoftonline.com")
        (self.work / "ms.pem").write_bytes(ms_key + ms_cert)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Authorize)
        self.server.world = self  # type: ignore[attr-defined]
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(self.work / "ms.pem")
        self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        rules = (f"MAP {NAME}:443 127.0.0.1:443, "
                 f"MAP login.microsoftonline.com:443 127.0.0.1:{self.server.server_address[1]}")  # fmt: skip
        flags = [f"--host-resolver-rules={rules}", "--ignore-certificate-errors"]
        self.browser = playwright.chromium.launch(channel="chrome", headless=not headed, args=flags)

    def _wait(self) -> None:
        transport = httpx.HTTPTransport(verify=False)  # noqa: S501 - Caddy's made-up authority, on this Mac only
        for _ in range(60):
            try:
                with httpx.Client(transport=transport, timeout=3) as client:
                    answer = client.get("https://127.0.0.1/health", headers={"Host": NAME},
                                        extensions={"sni_hostname": NAME})  # fmt: skip
                if answer.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(1)
        raise RuntimeError("the app did not answer through Caddy within a minute")

    def break_glass(self, action: str) -> str:
        return docker("exec", f"{self.tag}-app", "po-dashboard", "break-glass", action)

    def emergency_code(self) -> str:
        secret = base64.b32decode(self.code_secret)
        return breakglass.code_at(secret, int(time.time() // 30))

    def stop(self) -> None:
        if self.browser is not None:
            self.browser.close()
        if self.server is not None:
            self.server.shutdown()
        for args in (("rm", "-f", f"{self.tag}-caddy", f"{self.tag}-app"),
                     ("volume", "rm", "-f", f"{self.tag}-data", f"{self.tag}-secrets")):  # fmt: skip
            subprocess.run(["docker", *args], capture_output=True)
        shutil.rmtree(self.work, ignore_errors=True)
