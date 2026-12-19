"""Run by scripts/caddy_check.sh inside the container whose network the front door shares (TC-OPS-24). Plain sockets,
so that the name asked for, the headers and the size are exactly what each check says. Made-up data only."""

from __future__ import annotations

import json
import socket
import ssl
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

NAME = "po.test.example"
MB = 1024 * 1024
SEEN = Path("/tmp/seen.jsonl")  # noqa: S108 - inside a throwaway container


class StandIn(BaseHTTPRequestHandler):
    """Stands where the app stands, on 127.0.0.1:8000, and writes down what reached it."""

    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        self._answer()

    def do_POST(self) -> None:
        self._answer()

    def _answer(self) -> None:
        got = 0
        try:
            if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
                # an empty line is a stream cut off, not its end: only the last chunk of size 0 completes a body
                while True:
                    line = self.rfile.readline().strip()
                    if not line or not (size := int(line, 16)):
                        break
                    got += len(self.rfile.read(size))
                    self.rfile.readline()
                complete = line == b"0"
            else:
                wanted = int(self.headers.get("Content-Length", "0"))
                got = len(self.rfile.read(wanted))
                complete = got == wanted
        except (OSError, ValueError):
            complete = False
        record = {"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "got": got,
                  "complete": complete}
        with SEEN.open("a") as out:
            out.write(json.dumps(record) + "\n")
        body = b"stand-in"
        try:
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            self.close_connection = True

    def log_message(self, format: str, *args: object) -> None:
        pass


def connect(sni: str | None = NAME, alpn: str = "http/1.1") -> ssl.SSLSocket:
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # a made-up certificate authority stands in for Let's Encrypt
    context.set_alpn_protocols([alpn])
    return context.wrap_socket(socket.create_connection(("127.0.0.1", 443), timeout=30), server_hostname=sni or None)


def ask(path: str = "/", host: str = NAME, headers: tuple[str, ...] = (), body: bytes = b"", chunked: bool = False,
        sni: str = NAME) -> tuple[int, str]:
    """The status and the headers of the answer; (0, "") when the connection gets none."""
    lines = [f"{'POST' if body else 'GET'} {path} HTTP/1.1", f"Host: {host}", "Connection: close", *headers]
    if body:
        lines.append("Transfer-Encoding: chunked" if chunked else f"Content-Length: {len(body)}")
    try:
        with connect(sni) as s:
            try:
                s.sendall(("\r\n".join(lines) + "\r\n\r\n").encode())
                if chunked:
                    for i in range(0, len(body), 65536):
                        piece = body[i : i + 65536]
                        s.sendall(f"{len(piece):x}\r\n".encode() + piece + b"\r\n")
                    s.sendall(b"0\r\n\r\n")
                elif body:
                    s.sendall(body)
            except OSError:
                pass  # refused while still sending: the answer may be waiting
            answer = b""
            while b"\r\n\r\n" not in answer and (piece := s.recv(4096)):
                answer += piece
    except OSError:
        return 0, ""
    head = answer.split(b"\r\n\r\n")[0].decode("latin-1")
    return (int(head.split()[1]) if head.startswith("HTTP/") else 0), head.lower()


def listening(table: str, state: str | None) -> set[int]:
    rows = [line.split() for line in Path(f"/proc/net/{table}").read_text().splitlines()[1:]]
    return {int(r[1].rsplit(":", 1)[1], 16) for r in rows if state is None or r[3] == state}


def check(ok: bool, what: str) -> None:
    print(("ok: " if ok else "FAIL: ") + what, flush=True)
    if not ok:
        sys.exit(1)


def app_down() -> None:
    """Before the stand-in runs: the error Caddy then logs must not hold the callback's code."""
    for _ in range(40):
        status, _head = ask("/sign-in/microsoft/callback?code=CODE-THAT-MUST-NOT-BE-LOGGED&state=STATE-TOO",
                            headers=("Cookie: __Host-po_entra=COOKIE-THAT-MUST-NOT-BE-LOGGED",))
        if status:
            break
        time.sleep(0.5)  # the certificate is still being made
    check(status == 502, f"with the app down, a callback gets 502 (got {status})")


def behaviour() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8000), StandIn)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    SEEN.write_text("")

    def seen() -> list[dict]:
        time.sleep(0.3)
        records = [json.loads(line) for line in SEEN.read_text().splitlines()]
        SEEN.write_text("")
        return records

    tcp = listening("tcp", "0A") | listening("tcp6", "0A")
    ports = sorted(tcp)
    check(tcp == {443, 8000}, f"only 443 listens beside the app's own port: no admin interface, no port 80 ({ports})")
    udp = listening("udp", None) | listening("udp6", None)
    check(not udp, f"nothing listens on UDP, so no HTTP/3 ({sorted(udp)})")

    status, head = ask("/health")
    (record,) = seen()
    check(status == 200 and record["path"] == "/health", "the configured name reaches the app")
    check("\nserver:" not in head and "alt-svc" not in head, "no Server header, no HTTP/3 offered")
    with connect(alpn="h2") as s:
        check(s.selected_alpn_protocol() == "h2", "HTTP/2 is offered")

    status, _ = ask(headers=("X-Forwarded-For: 203.0.113.9", "X-Forwarded-For: 198.51.100.7", "X-Real-IP: 203.0.113.9",
                             "Forwarded: for=203.0.113.9", "X-Forwarded-Host: evil.example"))
    (record,) = seen()
    got = record["headers"]
    address = got.get("x-forwarded-for")
    check(status == 200 and address == "127.0.0.1", f"a forged address is replaced ({address})")
    check("x-real-ip" not in got and "forwarded" not in got, "no other address header gets through")
    check(got["host"] == NAME and got["x-forwarded-host"] == NAME, "the app is told the configured name only")

    status, _ = ask(host="evil.example")
    check(status != 200 and not seen(), f"another Host on this name's connection gets nothing (got {status})")
    status, _ = ask(host="evil.example", sni="evil.example")
    check(status == 0 and not seen(), "another name gets no certificate and no answer")
    status, _ = ask(host="127.0.0.1", sni="")
    check(status == 0 and not seen(), "a visit by address alone gets no answer")

    status, _ = ask(body=b"x" * (2 * MB))
    (record,) = seen()
    check(status == 200 and record["got"] == 2 * MB and record["complete"], "an upload of 2 MB passes")
    for chunked in (False, True):
        status, _ = ask(body=b"x" * (4 * MB), chunked=chunked)
        arrived = seen()
        reached = [(r["got"], r["complete"]) for r in arrived]
        check(status == 413 and all(got <= 3 * MB and not complete for got, complete in reached),
              f"4 MB{' in chunks' if chunked else ''} is refused and never reaches the app whole ({status}, {reached})")
    status, _ = ask(headers=("X-Big: " + "a" * (64 * 1024),))
    check(status != 200 and not seen(), f"64 KB of headers are refused (got {status})")

    with connect() as s:
        s.sendall(f"GET / HTTP/1.1\r\nHost: {NAME}\r\nX-Slow: ".encode())
        start = time.monotonic()
        try:
            while s.recv(4096):
                pass
        except TimeoutError:
            pass
        except OSError:
            pass
        waited = time.monotonic() - start
    check(waited < 20 and not seen(), f"a request whose headers never end is dropped (after {waited:.0f} s)")

    with socket.create_connection(("127.0.0.1", 443), timeout=10) as plain:
        plain.sendall(f"GET / HTTP/1.1\r\nHost: {NAME}\r\n\r\n".encode())
        answer = plain.recv(4096)
    check(b" 200 " not in answer and not seen(), "plain HTTP on 443 gets nothing from the app")


if __name__ == "__main__":
    {"app-down": app_down, "behaviour": behaviour}[sys.argv[1]]()
