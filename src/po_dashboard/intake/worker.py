"""Reading one document in a separate, locked-down process (PD-3.6, DEC-53).

Hostile attachments are expected. The readers (pypdf, Pillow, openpyxl, python-docx, Tesseract) have limits of their
own, but each is a large parser of bytes from strangers, and a fault in one must cost one document, not the app. So
every document is read by a fresh Python process that:

- gets the document on its standard input and answers on its standard output (JSON); it touches no database and no
  file store;
- is stopped after DOCUMENT_SECONDS together with any Tesseract it started (its own process group), and stops itself
  past MEMORY_BYTES (macOS does not enforce memory limits on a process, so a watchdog thread checks);
- runs in the macOS sandbox: no network, no file writes, no program but this Python and Tesseract, no system services
  (so it cannot ask Launch Services to open a web address, or send Apple Events), and nothing in the home folder
  except the Python it runs on and the app's own code: not the data folder (database, originals, backups, logs), not
  the Keychain files, not anyone's other files. Without a working sandbox nothing is read (DEC-101 (1)): the document
  waits. "Working" is checked by a probe run through the sandbox, not by the file `sandbox-exec` being there.

The app reads at most _ANSWER_LIMIT bytes of the answer and stops the reader past it, so a reader taken over by a
hostile file cannot fill the app's memory; and everything the reader started is stopped when it ends (security
review, 2026-12-03).

A crash, hang or blow-up ends as `failed` or `not_read` with fixed words. The child's error output is thrown away,
never logged: a traceback could quote the document (DEC-13).
"""

from __future__ import annotations

import json
import logging
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Sequence
from pathlib import Path

from po_dashboard.intake.text import MAX_TEXT_CHARS, NotReadable, ReaderUnavailable, Text, extract_text

DOCUMENT_SECONDS = 600.0  # a 50-page scan takes about 3 minutes of OCR; 150 noisy page images about 9
MEMORY_BYTES = 1536 * 1024 * 1024  # pypdf's own limits held its worst bomb to about 330 MB
MEMORY_EXIT = 86
SANDBOX = "/usr/bin/sandbox-exec"
PATH = "/usr/bin:/bin:/opt/homebrew/bin:/usr/local/bin"  # where the child looks for Tesseract
KEYCHAINS = Path("Library") / "Keychains"  # inside the home folder; joined in the app, never in the reading process
KINDS = frozenset({"body", "email", "pdf", "image", "spreadsheet", "word", "text"})
_EXTENSION = re.compile(r"[a-z0-9]{1,8}")
# The longest proper answer: every character escaped as a JSON surrogate pair (12 bytes). Anything longer is refused.
_ANSWER_LIMIT = 12 * MAX_TEXT_CHARS + 100_000

log = logging.getLogger(__name__)
_warned = threading.Event()


class ReaderFailed(Exception):
    """The reading process crashed or gave no proper answer. Fixed words only."""


# ---------------------------------------------------------------- the app's side


def _quoted(path: str) -> str:
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def profile(
    programs: Sequence[str], hidden: Sequence[Path], python_home: str | None = None,
    *, private: Path | None = None, readable: Sequence[str] = (),
) -> str:  # fmt: skip
    """The sandbox rules. Everything not named here is allowed, so Python and the readers work unchanged; later rules
    win over earlier ones.

    `python_home` is the Python installation's own folder (`sys.base_prefix`): its programs may run too, because the
    python.org build of Python restarts itself through `Python.app` inside that folder, and the sandbox refused it
    (DEF-011, seen on GitHub's Macs). No program outside it, except those named, can run.

    Nothing in `private` (the home folder) can be read or listed, except the `readable` folders inside it (the Python
    and the app's code). `hidden` folders stay unreadable even inside a readable one."""
    allowed = sorted({p for program in programs for p in (program, os.path.realpath(program))})
    may_run = " ".join(f"(literal {_quoted(p)})" for p in allowed)
    if python_home:
        may_run += f" (subpath {_quoted(os.path.realpath(python_home))})"
    rules = [
        "(version 1)",
        "(allow default)",
        "(deny network*)",
        "(deny mach-lookup)",  # no system services: Launch Services could open a URL in a browser (DEF-045)
        "(deny appleevent-send)",
        "(deny file-write*)",
        '(allow file-write* (literal "/dev/null"))',
        "(deny process-exec*)",
        f"(allow process-exec* {may_run})",
    ]
    if private is not None:
        # the contents of files and folders, not their metadata: following a path to Python needs a look at each
        # folder on the way, and a folder's listing is its contents, so it stays refused
        rules.append(f"(deny file-read-data (subpath {_quoted(os.path.realpath(private))}))")
        folders = sorted({os.path.realpath(folder) for folder in readable})
        if folders:
            rules.append("(allow file-read-data " + " ".join(f"(subpath {_quoted(f)})" for f in folders) + ")")
    rules += [f"(deny file-read* (subpath {_quoted(os.path.realpath(folder))}))" for folder in hidden]
    return "\n".join(rules)


def _readable() -> list[str]:
    """What the reading process must read inside the home folder: the virtual environment, the Python it is built on,
    and the folder that holds the app's package (`src`, which holds nothing else)."""
    import po_dashboard

    return [sys.prefix, sys.base_prefix, str(Path(po_dashboard.__file__).resolve().parent.parent)]


_PROBE = """
import ctypes, json, os, socket, sys
def denied(action):
    try:
        action()
    except PermissionError:
        return True
    except OSError:
        return False
    return False
def service():
    lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    port = ctypes.c_uint()
    if lib.bootstrap_look_up(ctypes.c_uint.in_dll(lib, "bootstrap_port"), b"com.apple.coreservices.launchservicesd",
                             ctypes.byref(port)) != 0:
        raise PermissionError
hidden, home = sys.argv[1], sys.argv[2]
print(json.dumps({
    "network": denied(lambda: socket.create_connection(("127.0.0.1", 9), timeout=2)),
    "write": denied(lambda: open(os.path.join(hidden, "written"), "w")),
    "hidden": denied(lambda: open(os.path.join(hidden, "probe")).read()),
    "home": denied(lambda: os.listdir(home)),
    "services": denied(service),
}))
"""
_PROBE_RETRY_SECONDS = 300.0
_fence: dict[str, float | bool] = {}
_fence_lock = threading.Lock()


def sandbox_present() -> bool:
    """True when the reader has a working fence. Today that is the macOS sandbox, proved by a probe run through it
    (cached; a failure is tried again after five minutes); the Linux reader container (ARCHITECTURE §18.2) adds its
    own check. With no working fence nothing is read (DEC-101 (1))."""
    if not Path(SANDBOX).exists():
        return False
    with _fence_lock:
        if _fence.get("ok") is True:
            return True
        if time.monotonic() - float(_fence.get("at", -1e9)) < _PROBE_RETRY_SECONDS:
            return False
        ok = _probe()
        _fence.update(ok=ok, at=time.monotonic())
        if not ok:
            log.error("The document reader's sandbox did not hold in its self-check: documents wait (DEC-101).")
        return ok


def _probe() -> bool:
    """Run a small script through the same rules the reader gets and check that each fence holds."""
    with tempfile.TemporaryDirectory() as folder:
        hidden = Path(folder) / "hidden"
        hidden.mkdir()
        (hidden / "probe").write_text("x")
        rules = profile([sys.executable], [hidden], sys.base_prefix, private=Path.home(), readable=_readable())
        try:
            done = subprocess.run(  # noqa: S603 - a fixed command and script
                [SANDBOX, "-p", rules, sys.executable, "-I", "-c", _PROBE, str(hidden), str(Path.home())],
                capture_output=True, timeout=60, env={"PATH": PATH, "LANG": "en_US.UTF-8"}, cwd="/",
            )  # fmt: skip
            found = json.loads(done.stdout)
        except (OSError, subprocess.SubprocessError, ValueError):
            return False
    return done.returncode == 0 and isinstance(found, dict) and set(found) == {
        "network", "write", "hidden", "home", "services"} and all(v is True for v in found.values())  # fmt: skip


def command(kind: str, extension: str, memory: int, hidden: Sequence[Path]) -> list[str]:
    inner = [sys.executable, "-I", "-B", "-m", "po_dashboard.intake.worker", kind, extension, str(memory)]
    if not sandbox_present():
        if not _warned.is_set():
            _warned.set()
            log.error("No working sandbox for the document reader: documents wait and are not read (DEC-101).")
        raise ReaderUnavailable("the sandbox the reader must run in is missing or not working")
    tesseract = shutil.which("tesseract", path=PATH)
    programs = [sys.executable, *([tesseract] if tesseract else [])]
    home = Path.home()
    rules = profile(programs, [*hidden, home / KEYCHAINS], sys.base_prefix, private=home, readable=_readable())
    return [SANDBOX, "-p", rules, *inner]


def _stop(child: subprocess.Popen[bytes]) -> None:
    """Stop the reader and everything it started (its own process group)."""
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        if child.poll() is None:
            child.kill()


def _run(command_: list[str], data: bytes, env: dict[str, str], seconds: float) -> tuple[int, bytes, str | None]:
    """(exit code, answer, what went wrong). The answer is read as it comes and the reader is stopped once it passes
    _ANSWER_LIMIT, so the app never holds more than that (DEF-047). Whatever it started is stopped when it ends, even
    after a normal exit (DEF-048)."""
    got = bytearray()
    problem: list[str] = []
    with subprocess.Popen(  # noqa: S603 - a fixed command; the document goes in on stdin, never as an argument
        command_, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, cwd="/",
        start_new_session=True,
    ) as child:  # fmt: skip
        stdin, stdout = child.stdin, child.stdout
        assert stdin is not None and stdout is not None  # noqa: S101 - both are pipes, as asked

        def feed() -> None:
            try:
                stdin.write(data)
                stdin.close()
            except OSError:  # the reader stopped reading (it crashed, or was stopped): nothing more to give it
                pass

        def drain() -> None:
            while chunk := stdout.read1(1 << 16):  # type: ignore[attr-defined]  # a buffered pipe has read1
                if len(got) + len(chunk) > _ANSWER_LIMIT:
                    problem.append("flood")
                    _stop(child)
                    return
                got.extend(chunk)

        helpers = [threading.Thread(target=feed, daemon=True), threading.Thread(target=drain, daemon=True)]
        for helper in helpers:
            helper.start()
        try:
            child.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            problem.append("timeout")
        _stop(child)
        child.wait()
        for helper in helpers:
            helper.join(timeout=5)
    return child.returncode, bytes(got), (problem[0] if problem else None)


def read_isolated(
    kind: str, filename: str, data: bytes, *, hidden: Sequence[Path] = (),
    seconds: float = DOCUMENT_SECONDS, memory: int = MEMORY_BYTES,
) -> Text:  # fmt: skip
    """The text of one document, read in a locked-down process. Raises what `extract_text` raises (NotReadable,
    ReaderUnavailable) and ReaderFailed when the process itself fails. `hidden` folders cannot be read by it."""
    if kind not in KINDS:
        raise NotReadable("a kind of file the app does not read")
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    extension = extension if _EXTENSION.fullmatch(extension) else "-"
    env = {"PATH": PATH, "LANG": "en_US.UTF-8", "OMP_THREAD_LIMIT": "1"}
    returncode, out, problem = _run(command(kind, extension, memory, hidden), data, env, seconds)
    if problem == "timeout":
        raise NotReadable("reading the file took too long")
    if returncode == MEMORY_EXIT:
        raise NotReadable("reading the file needed too much memory")
    if problem == "flood" or returncode != 0:
        raise ReaderFailed("the reader stopped unexpectedly")
    return _answer(out)


def _answer(out: bytes) -> Text:
    try:
        answer = json.loads(out)
        state = answer["state"]
    except (ValueError, TypeError, KeyError):
        raise ReaderFailed("the reader gave an answer the app does not understand") from None
    if state == "read" and isinstance(answer.get("text"), str):
        pages = answer.get("pages")
        return Text(answer["text"], pages if isinstance(pages, int) and not isinstance(pages, bool) else None)
    if state == "waiting":
        raise ReaderUnavailable("a program the reader needs is missing")
    if state in ("not_read", "failed") and isinstance(answer.get("reason"), str):
        reason = answer["reason"][:200]
        raise NotReadable(reason) if state == "not_read" else ReaderFailed(reason)
    raise ReaderFailed("the reader gave an answer the app does not understand")


# ---------------------------------------------------------------- the reading process


def _watch_memory(limit: int) -> None:
    unit = 1 if sys.platform == "darwin" else 1024  # ru_maxrss is bytes on macOS, kilobytes on Linux

    def check() -> None:
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * unit > limit:
            os._exit(MEMORY_EXIT)

    def watch() -> None:
        while True:
            check()
            time.sleep(0.05)

    check()  # once now, then every 50 ms
    threading.Thread(target=watch, daemon=True).start()


def main(argv: Sequence[str]) -> int:
    kind, extension, memory = argv[0], argv[1], int(argv[2])
    _watch_memory(memory)
    data = sys.stdin.buffer.read()
    name = "document" if extension == "-" else f"document.{extension}"
    answer: dict[str, object]
    try:
        found = extract_text(kind, name, data)
        answer = {"state": "read", "text": found.text, "pages": found.pages}
    except ReaderUnavailable:
        answer = {"state": "waiting"}
    except NotReadable as why:
        answer = {"state": "not_read", "reason": str(why)}
    except Exception as problem:  # a hostile or broken file: the kind of error only, never its contents
        answer = {"state": "failed", "reason": f"could not be opened ({type(problem).__name__})"}
    sys.stdout.buffer.write(json.dumps(answer).encode("ascii"))
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
