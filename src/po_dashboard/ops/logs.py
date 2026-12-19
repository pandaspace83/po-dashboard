"""Logging (engineering review, 2026-11-10; DEC-13). One local file, `logs/app.log` in the data folder, owner-only and
rotated. Records hold ids, counts, routes and timings: never a subject, a document, a file name, a query string, a
password or a token. Nothing leaves this Mac (DEC-01).

What other code prints to standard error is kept by Docker and shown to the support user, so it is held to the same rule
(DEF-065): the kind of error and where it happened, never its words."""

from __future__ import annotations

import logging
import os
import re
import secrets
import threading
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOGGER = "po_dashboard"
LOG_NAME = "app.log"
FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"
_NUMBER = re.compile(r"/\d+(?=/|$)")


def configure(data_dir: Path, level: int = logging.INFO) -> Path:
    """Send the app's own log to data_dir/logs/app.log (600, 1 MB, five files kept). Safe to call twice."""
    folder = data_dir / "logs"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    folder.chmod(0o700)
    path = folder / LOG_NAME
    if not path.exists():
        os.close(os.open(path, os.O_WRONLY | os.O_CREAT, 0o600))
    logger = logging.getLogger(LOGGER)
    logger.setLevel(level)
    if not any(isinstance(h, RotatingFileHandler) and h.baseFilename == str(path) for h in logger.handlers):
        handler = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=5, encoding="utf-8")
        handler.setFormatter(logging.Formatter(FORMAT))
        logger.addHandler(handler)
    logger.propagate = False
    return path


def request_id() -> str:
    return secrets.token_hex(6)


def route_of(path: str) -> str:
    """A path with its numbers masked and no query string: /orders/17/close becomes /orders/{n}/close."""
    return _NUMBER.sub("/{n}", path)[:120]


def kind_and_place(problem: BaseException | None) -> str:
    """`ValueError at matcher.py:41 parse < runner.py:80 read`, and the same for the errors behind it. Never an error's
    words: they can quote the document or the value it choked on."""
    parts: list[str] = []
    while problem is not None and len(parts) < 4:
        steps = list(traceback.walk_tb(problem.__traceback__))[-8:]
        place = " < ".join(f"{Path(f.f_code.co_filename).name}:{n} {f.f_code.co_name}" for f, n in reversed(steps))
        parts.append(type(problem).__name__ + (f" at {place}" if place else ""))
        problem = problem.__cause__ or (None if problem.__suppress_context__ else problem.__context__)
    return ", from ".join(parts)


class _NoWords(logging.Formatter):
    """The web server's own one-line messages are fixed words and are kept. Anything else may hold an error's words (the
    last-resort message of asyncio does), so only who said it and where is printed."""

    def format(self, record: logging.LogRecord) -> str:
        said = f"({record.module}:{record.lineno})"
        if record.name.startswith("uvicorn"):
            said = record.getMessage().strip().partition("\n")[0][:200]
        problem = record.exc_info[1] if record.exc_info else None
        line = f"{self.formatTime(record)} {record.levelname} {record.name} {said}"
        return f"{line} {kind_and_place(problem)}" if problem else line


def no_words_on_stderr() -> None:
    """For the served app: every warning and error that other code logs, and every thread that dies, goes to standard
    error as a kind and a place. Without this, uvicorn and asyncio print the whole error."""
    handler = logging.StreamHandler()
    handler.setFormatter(_NoWords())
    logging.getLogger().addHandler(handler)

    def thread_died(args: threading.ExceptHookArgs) -> None:
        problem = args.exc_value
        if problem is not None:
            logging.getLogger("thread").error("", exc_info=(type(problem), problem, args.exc_traceback))

    threading.excepthook = thread_died
