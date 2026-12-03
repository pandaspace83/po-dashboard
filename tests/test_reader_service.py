"""The reader container's supervisor and the app's side of its socket (GL-4, DEC-101 (1), ARCHITECTURE §18.2).

These run anywhere: the reading process is replaced by a stand-in, and the socket lives in a short temporary folder.
The fences themselves (user, capabilities, network, data, writes, init) are proved in Docker by
scripts/container_check.sh (TC-OPS-14)."""

from __future__ import annotations

import json
import shutil
import socket
import tempfile
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from po_dashboard.intake import reader_service, worker
from po_dashboard.intake.text import NotReadable, ReaderUnavailable

GOOD_PROBE = json.dumps({name: True for name in worker.PROBE_CHECKS}).encode()


class Runs:
    """Stands in for worker._run: records each call and answers as told."""

    def __init__(
        self, answer: tuple[int, bytes, str | None] = (0, b'{"state": "read", "text": "hi", "pages": 1}', None)
    ):
        self.answer = answer
        self.calls: list[dict[str, Any]] = []

    def __call__(self, command: list[str], data: bytes, env: dict[str, str], seconds: float, *, user: int | None):
        self.calls.append({"command": command, "data": data, "env": env, "seconds": seconds, "user": user})
        if "--probe" in command:
            return 0, GOOD_PROBE, None
        return self.answer


def ask(raw: bytes, runs: Runs, callers: Any = None) -> bytes:
    """Send `raw` to `handle` over a socket pair and return everything it answers."""
    app, supervisor = socket.socketpair()
    with app, supervisor:
        app.sendall(raw)
        app.shutdown(socket.SHUT_WR)
        reader_service.handle(supervisor, user=10003, run=runs, callers=callers)
        supervisor.close()
        got = b""
        try:
            while piece := app.recv(65536):
                got += piece
        except ConnectionResetError:  # Linux resets a socket closed with unread data; macOS just says it is closed
            pass
    return got


def read_request(**changes: Any) -> bytes:
    request = {"op": "read", "kind": "pdf", "extension": "pdf", "seconds": 600, "memory": worker.MEMORY_BYTES,
               "size": 5} | changes  # fmt: skip
    return json.dumps(request).encode() + b"\n" + b"%PDF-"


# ---- the supervisor


def test_a_document_is_passed_to_a_fresh_reading_process_as_the_worker_user() -> None:
    runs = Runs()
    got = ask(read_request(), runs)
    header, _, body = got.partition(b"\n")
    assert json.loads(header) == {"exit": 0, "problem": None} and json.loads(body)["text"] == "hi"
    (call,) = runs.calls
    assert call["data"] == b"%PDF-" and call["user"] == 10003 and call["seconds"] == 600
    assert call["command"][1:] == [
        "-I",
        "-B",
        "-m",
        "po_dashboard.intake.worker",
        "pdf",
        "pdf",
        str(worker.MEMORY_BYTES),
    ]
    assert call["env"] == {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "OMP_THREAD_LIMIT": "1"}  # no home, nothing else


def test_the_probe_runs_as_the_same_user_under_the_same_limits() -> None:
    runs = Runs()
    header, _, body = ask(b'{"op": "probe"}\n', runs).partition(b"\n")
    assert json.loads(header)["exit"] == 0 and json.loads(body) == json.loads(GOOD_PROBE)
    assert runs.calls[0]["user"] == 10003 and runs.calls[0]["command"][-2:] == ["--probe", str(worker.MEMORY_BYTES)]


def test_a_stop_and_its_reason_go_back_to_the_app() -> None:
    header, _, _ = ask(read_request(), Runs((-9, b"", "timeout"))).partition(b"\n")
    assert json.loads(header) == {"exit": -9, "problem": "timeout"}


@pytest.mark.parametrize(
    "raw",
    [
        read_request(kind="program"),
        read_request(extension="../../x"),
        read_request(extension="pdf exe"),
        read_request(seconds=0),
        read_request(seconds=99_999),
        read_request(seconds=True),
        read_request(memory=8 * 1024**3),
        read_request(memory="lots"),
        read_request(size=60 * 1024 * 1024),
        read_request(size=-1),
        read_request(size=50),  # promises more than it sends
        b'{"op": "shell", "command": "id"}\n',
        b"[1, 2]\n",
        b"not json\n",
        b"{" + b" " * 2000 + b"}\n",  # a header past the limit
        b"",
    ],
)
def test_anything_unexpected_gets_no_answer_and_runs_nothing(raw: bytes) -> None:
    runs = Runs()
    assert ask(raw, runs) == b"" and runs.calls == []


def test_only_the_app_user_is_answered() -> None:
    runs = Runs()
    assert ask(read_request(), runs, callers=(-12345,)) == b"" and runs.calls == []
    if hasattr(socket, "SO_PEERCRED"):  # Linux: the kernel names the caller, and the right one is answered
        import os

        assert ask(read_request(), runs, callers=(os.getuid(),)).startswith(b'{"exit": 0')


def test_the_self_check_needs_every_fence() -> None:
    assert reader_service.self_check(user=10003, run=Runs())
    for broken in [{**json.loads(GOOD_PROBE), "network": False}, {"user": True}, "nonsense"]:

        def run(*_args: object, answer: object = broken, **_kw: object) -> tuple[int, bytes, None]:
            return 0, json.dumps(answer).encode(), None

        assert not reader_service.self_check(user=10003, run=run)
    assert not reader_service.self_check(user=10003, run=lambda *a, **k: (1, GOOD_PROBE, None))
    assert not reader_service.self_check(user=10003, run=lambda *a, **k: (0, b"", "timeout"))


def test_as_process_one_or_without_a_passing_self_check_it_serves_nothing(
    monkeypatch: pytest.MonkeyPatch, short_dir: Path
) -> None:
    """DEF-052: as process 1 nothing reaps a stopped reader's children, so it refuses to start."""
    monkeypatch.setattr(reader_service.os, "getpid", lambda: 1)
    assert reader_service.serve(short_dir, run=Runs(), callers=None) == 1
    monkeypatch.setattr(reader_service.os, "getpid", lambda: 2)
    assert reader_service.serve(short_dir, run=lambda *a, **k: (0, b"{}", None), callers=None) == 1
    assert not (short_dir / reader_service.SOCKET_NAME).exists()


# ---- the app's side of the socket


@pytest.fixture
def short_dir() -> Iterator[Path]:
    folder = Path(tempfile.mkdtemp(prefix="rd", dir="/tmp"))  # a socket path must stay short (104 bytes on macOS)
    yield folder
    shutil.rmtree(folder, ignore_errors=True)


@pytest.fixture
def reader(short_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Runs]:
    """A supervisor serving on a socket in a thread, with the app pointed at it."""
    runs = Runs()
    monkeypatch.setattr(reader_service.os, "getpid", lambda: 2)  # not process 1, whatever runs the tests
    stopping = threading.Event()
    thread = threading.Thread(
        target=reader_service.serve, args=(short_dir,),
        kwargs={"run": runs, "callers": None, "user": None, "stop": stopping.is_set}, daemon=True,
    )  # fmt: skip
    thread.start()
    path = short_dir / reader_service.SOCKET_NAME
    for _ in range(500):  # the file appears at bind(), a moment before listen(): wait until a connection is taken
        try:
            with socket.socket(socket.AF_UNIX) as probe:
                probe.connect(str(path))
            break
        except OSError:
            time.sleep(0.02)
    monkeypatch.setenv(worker.READER_SOCKET_ENV, str(path))
    monkeypatch.setattr(worker, "_fence", {})
    yield runs
    stopping.set()
    try:  # wake the accept loop so it sees the stop
        with socket.socket(socket.AF_UNIX) as poke:
            poke.connect(str(path))
    except OSError:
        pass


def test_the_app_reads_through_the_reader_once_it_has_passed_its_probe(reader: Runs) -> None:
    assert worker.read_isolated("pdf", "Invoice.PDF", b"%PDF-1.7 bytes").text == "hi"
    # the supervisor's own probe at start-up, the app's probe, then the read
    assert [c["command"][-2] for c in reader.calls] == ["--probe", "--probe", "pdf"]
    assert reader.calls[-1]["data"] == b"%PDF-1.7 bytes"


def test_the_readers_stop_reasons_mean_what_they_mean_on_a_mac(reader: Runs) -> None:
    reader.answer = (-9, b"", "timeout")
    with pytest.raises(NotReadable, match="too long"):
        worker.read_isolated("pdf", "a.pdf", b"x")
    reader.answer = (worker.MEMORY_EXIT, b"", None)
    with pytest.raises(NotReadable, match="memory"):
        worker.read_isolated("pdf", "a.pdf", b"x")
    reader.answer = (0, b'{"state": "failed", "reason": "could not be opened (KeyError)"}', None)
    with pytest.raises(worker.ReaderFailed):
        worker.read_isolated("pdf", "a.pdf", b"x")


def test_an_answer_past_the_limit_is_a_flood(reader: Runs, monkeypatch: pytest.MonkeyPatch) -> None:
    assert worker.sandbox_present()  # the probe first, at the real limit
    monkeypatch.setattr(worker, "_ANSWER_LIMIT", 100)
    reader.answer = (0, b"x" * 500, None)
    with pytest.raises(worker.ReaderFailed):
        worker.read_isolated("pdf", "a.pdf", b"x")


def test_a_reader_that_cannot_be_reached_leaves_the_document_waiting_without_hanging(
    short_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DEF-050: the probe failed to reach the reader and its error path took the fence lock it already held."""
    monkeypatch.setenv(worker.READER_SOCKET_ENV, str(short_dir / "nobody.sock"))
    monkeypatch.setattr(worker, "_fence", {})
    done = threading.Event()

    def go() -> None:
        with pytest.raises(ReaderUnavailable):
            worker.read_isolated("pdf", "a.pdf", b"x")
        done.set()

    threading.Thread(target=go, daemon=True).start()
    assert done.wait(10), "reading with no reader hung (DEF-050)"
    assert worker.sandbox_present() is False


def test_a_reader_that_goes_away_after_passing_is_proved_again(reader: Runs, short_dir: Path) -> None:
    assert worker.sandbox_present()
    (short_dir / reader_service.SOCKET_NAME).unlink()  # the reader container restarts
    with pytest.raises(ReaderUnavailable):
        worker.read_isolated("pdf", "a.pdf", b"x")
    assert worker._fence == {}  # nothing is read until the probe passes again


def test_without_a_socket_the_mac_sandbox_is_still_the_reader(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(worker.READER_SOCKET_ENV, raising=False)
    monkeypatch.setattr(worker, "SANDBOX", "/nonexistent/sandbox-exec")
    with pytest.raises(ReaderUnavailable):
        worker.read_isolated("pdf", "a.pdf", b"x")


def test_in_the_container_a_stop_reaches_every_process_of_the_worker_user(monkeypatch: pytest.MonkeyPatch) -> None:
    """DEF-051: the supervisor holds no capability to signal another user's process, so a stop runs as that user."""
    stopped: list[int] = []
    monkeypatch.setattr(worker, "_stop_user", stopped.append)
    worker._run(["sleep", "30"], b"", {"PATH": "/bin:/usr/bin"}, 0.5, user=None)  # the Mac way: no user stop
    assert stopped == []
    import sys

    if sys.platform.startswith("linux") and __import__("os").getuid() == 0:  # only root may start another user
        worker._run(["sleep", "30"], b"", {"PATH": "/bin:/usr/bin"}, 0.5, user=10003)
        assert stopped == [10003]


def test_the_reading_process_sets_no_limits_outside_linux(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    set_: list[object] = []
    monkeypatch.setattr(worker.resource, "setrlimit", lambda *a: set_.append(a))
    monkeypatch.setattr(sys, "platform", "darwin")
    worker.lock_down(worker.MEMORY_BYTES)
    assert set_ == []
    monkeypatch.setattr(sys, "platform", "linux")
    worker.lock_down(worker.MEMORY_BYTES)
    limits = {limit: value for limit, value in set_}  # type: ignore[misc]
    assert limits[worker.resource.RLIMIT_FSIZE] == (0, 0) and limits[worker.resource.RLIMIT_CORE] == (0, 0)
    assert limits[worker.resource.RLIMIT_AS] == (worker.MEMORY_BYTES, worker.MEMORY_BYTES)
