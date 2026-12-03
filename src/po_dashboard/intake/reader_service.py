"""The reader container's supervisor (GL-4, DEC-101 (1), ARCHITECTURE §18.2): `po-dashboard reader`.

It runs in a container with no network, a read-only root, no data and no secrets, as root with only the two
capabilities that let it start a process as another user. It listens on a socket in a folder that only the app's group
can enter, answers only the app's user (the kernel says who is calling), and handles one request at a time:

- `read`: the document comes in after a header line; a fresh `po_dashboard.intake.worker` process reads it as the
  worker user, under the kernel's limits, and is stopped with everything it started when it ends or at its time limit;
  the answer goes back after a header line, cut at the answer limit;
- `probe`: the same process, as the same user and under the same limits, reports whether each fence holds.

The supervisor never opens the document itself: it passes bytes along. It writes nothing but its socket, logs ids and
fixed words only, and refuses to serve if its own probe fails at start-up.
"""

from __future__ import annotations

import json
import logging
import os
import re
import socket
import struct
import sys
from collections.abc import Callable, Collection
from pathlib import Path

from po_dashboard.intake import worker
from po_dashboard.mail.source import MAX_MESSAGE_BYTES

SOCKET_DIR = Path("/run/reader")
SOCKET_NAME = "reader.sock"
APP_UID = 10001  # the app container's user: the only caller answered
HEADER_LIMIT = 1024
SEND_SECONDS = 60.0  # a caller that does not finish sending in time is dropped
PROBE_SECONDS = 60.0
ENV = {"PATH": worker.LINUX_PATH, "LANG": "C.UTF-8", "OMP_THREAD_LIMIT": "1"}  # a cleared environment, no home
_EXTENSION = re.compile(r"[a-z0-9]{1,8}|-")

log = logging.getLogger(__name__)

Runner = Callable[..., tuple[int, bytes, str | None]]


class Refused(Exception):
    """A request the supervisor does not serve. Fixed words."""


def reading_command(kind: str, extension: str, memory: int) -> list[str]:
    return [sys.executable, "-I", "-B", "-m", "po_dashboard.intake.worker", kind, extension, str(memory)]


def probe_command(memory: int = worker.MEMORY_BYTES) -> list[str]:
    return [sys.executable, "-I", "-B", "-m", "po_dashboard.intake.worker", "--probe", str(memory)]


def _peer_uid(conn: socket.socket) -> int | None:
    """The caller's user id, from the kernel (Linux only)."""
    if not hasattr(socket, "SO_PEERCRED"):
        return None
    raw = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    return int(struct.unpack("3i", raw)[1])


def _read_line(conn: socket.socket, limit: int) -> bytes:
    got = bytearray()
    while len(got) <= limit:
        piece = conn.recv(1)
        if not piece:
            raise Refused("the request ended early")
        if piece == b"\n":
            return bytes(got)
        got += piece
    raise Refused("the request header is too long")


def _read_exact(conn: socket.socket, size: int) -> bytes:
    got = bytearray()
    while len(got) < size:
        piece = conn.recv(min(1 << 16, size - len(got)))
        if not piece:
            raise Refused("the document ended early")
        got += piece
    return bytes(got)


def _whole(value: object, low: int, high: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
        raise Refused("a number in the request is out of range")
    return value


def handle(conn: socket.socket, *, user: int | None, run: Runner, callers: Collection[int] | None) -> None:
    """Serve one request on `conn`. Anything unexpected closes the connection with no answer: the app treats that as
    a reader it could not use, and the document waits."""
    conn.settimeout(SEND_SECONDS)
    if callers is not None and _peer_uid(conn) not in callers:
        log.warning("reader: refused a caller that is not the app")
        return
    try:
        request = json.loads(_read_line(conn, HEADER_LIMIT))
        if not isinstance(request, dict):
            raise Refused("the request is not an object")
        if request.get("op") == "probe":
            code, out, problem = run(probe_command(), b"", ENV, PROBE_SECONDS, user=user)
        elif request.get("op") == "read":
            kind, extension = request.get("kind"), request.get("extension")
            if kind not in worker.KINDS or not isinstance(extension, str) or not _EXTENSION.fullmatch(extension):
                raise Refused("a kind or extension the reader does not take")
            seconds = request.get("seconds")
            if (
                not isinstance(seconds, (int, float))
                or isinstance(seconds, bool)
                or not 0 < seconds <= worker.DOCUMENT_SECONDS
            ):
                raise Refused("a time limit out of range")
            memory = _whole(request.get("memory"), 64 * 1024 * 1024, worker.MEMORY_BYTES)
            data = _read_exact(conn, _whole(request.get("size"), 0, MAX_MESSAGE_BYTES))
            code, out, problem = run(reading_command(kind, extension, memory), data, ENV, float(seconds), user=user)
        else:
            raise Refused("an unknown request")
    except (Refused, ValueError, OSError) as why:
        log.warning("reader: request refused (%s)", type(why).__name__)
        return
    try:
        conn.sendall(json.dumps({"exit": code, "problem": problem}).encode("ascii") + b"\n" + out)
    except OSError:
        log.warning("reader: the app went away before the answer was sent")


def self_check(*, user: int | None, run: Runner) -> bool:
    """The reader's own probe, before it serves anything (§18.2)."""
    try:
        code, out, problem = run(probe_command(), b"", ENV, PROBE_SECONDS, user=user)
        found = json.loads(out)
    except (OSError, ValueError):
        return False
    ok = code == 0 and problem is None and found == {name: True for name in worker.PROBE_CHECKS}
    if not ok and isinstance(found, dict):
        log.error("reader: self-check failed: %s", sorted(k for k, v in found.items() if v is not True))
    return ok


def serve(
    folder: Path = SOCKET_DIR, *, user: int | None = worker.WORKER_UID, run: Runner = worker._run,
    callers: Collection[int] | None = (APP_UID,), stop: Callable[[], bool] = lambda: False,
) -> int:  # fmt: skip
    """Listen and serve one request at a time until `stop()`. Returns 1 at once if the self-check fails, or if the
    supervisor is process 1: then nothing reaps a stopped reader's orphaned children, and zombies would use up the
    container's process limit (DEF-052). The container runs with an init in front (`init: true`)."""
    if os.getpid() == 1:
        log.error("reader: running as process 1 with no init to reap stopped readers; serving nothing (DEF-052)")
        return 1
    if not self_check(user=user, run=run):
        log.error("reader: the fence did not hold; serving nothing (DEC-101 (1))")
        return 1
    path = folder / SOCKET_NAME
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        path.unlink(missing_ok=True)
        old = os.umask(0o117)  # the socket: owner and group (the app's group) only
        try:
            server.bind(str(path))
        finally:
            os.umask(old)
        server.listen(4)
        log.info("reader: ready")
        while not stop():
            conn, _ = server.accept()
            with conn:
                handle(conn, user=user, run=run, callers=callers)
    return 0
