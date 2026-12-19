"""Logging (engineering review, 2026-11-10; DEC-13): useful lines, no secrets, no message text, private files."""

from __future__ import annotations

import logging
import re
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from po_dashboard.assistant.live import read_only_engine
from po_dashboard.ops import logs
from po_dashboard.web import create_app
from test_gate import ORIGIN, PW, admin_client, env, new_client, sign_in, token_in  # noqa: F401


@pytest.fixture
def log_file(env):  # noqa: ANN001, ANN201, F811
    path = logs.configure(env[2].data_dir)
    yield path
    logger = logging.getLogger(logs.LOGGER)
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)
    logger.propagate = True


def lines(path: Path) -> list[str]:
    for handler in logging.getLogger(logs.LOGGER).handlers:
        handler.flush()
    return path.read_text(encoding="utf-8").splitlines()


def test_every_response_has_a_request_id_and_a_time_and_one_log_line(admin_client: TestClient, log_file: Path) -> None:  # noqa: F811
    response = admin_client.get("/orders")
    rid = response.headers["x-request-id"]
    assert re.fullmatch(r"[0-9a-f]{12}", rid) and re.fullmatch(r"app;dur=\d+", response.headers["server-timing"])
    mine = [line for line in lines(log_file) if f"id={rid}" in line]
    assert len(mine) == 1 and "GET /orders status=200" in mine[0] and re.search(r"ms=\d+", mine[0])


def test_the_log_has_the_route_and_never_the_query_text_or_the_ids(admin_client: TestClient, log_file: Path) -> None:  # noqa: F811
    admin_client.get("/orders?q=SECRET-VENDOR-QUERY&sort=vendor")
    admin_client.get("/orders/987654")
    text = "\n".join(lines(log_file))
    assert "SECRET-VENDOR-QUERY" not in text and "987654" not in text and "/orders/{n}" in text


def test_no_password_or_token_reaches_the_log(env, log_file: Path, caplog) -> None:  # noqa: ANN001, F811
    caplog.set_level(logging.DEBUG)
    client = new_client(env[0])
    form = client.get("/sign-in")
    client.post(
        "/sign-in",
        data={"email": "boss@example.com", "password": "SENTINEL-WRONG-PASSWORD-77", "csrf_token": token_in(form.text)},
        headers=ORIGIN,
    )
    assert sign_in(client, "boss@example.com").status_code in (200, 303)
    cookie = client.cookies.get("po_session") or ""
    text = "\n".join(lines(log_file)) + caplog.text
    assert "SENTINEL-WRONG-PASSWORD-77" not in text and PW not in text
    assert cookie == "" or cookie not in text


def test_an_unhandled_error_logs_its_type_and_route_but_not_its_message(env, log_file: Path) -> None:  # noqa: ANN001, F811
    app = env[0]

    def boom() -> None:
        raise RuntimeError("SECRET-BODY-TEXT from a vendor email")

    app.add_api_route("/boom", boom)
    client = new_client(app)
    sign_in(client, "boss@example.com")
    safe = TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False)
    safe.cookies.update(client.cookies)
    assert safe.get("/boom").status_code == 500
    text = "\n".join(lines(log_file))
    assert "unhandled" in text and "RuntimeError" in text and "/boom" in text and "SECRET-BODY-TEXT" not in text


def test_what_the_web_server_prints_has_the_kind_of_error_and_the_place_but_not_its_words(env, log_file: Path) -> None:  # noqa: ANN001, F811
    """DEF-065: uvicorn printed the whole error, with its words and the database's values, to the container's log.
    Served in a process of its own, as `po-dashboard serve` does, because only there does standard error fill up."""
    script = """
import sys, threading, time, urllib.error, urllib.request
from pathlib import Path
from sqlalchemy import text
from po_dashboard import cli
from po_dashboard.auth import gate
from po_dashboard.config import Settings
from po_dashboard.db.migrate import upgrade
from po_dashboard.web import create_app
import asyncio, logging, socket
with socket.socket() as s:
    s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
settings = Settings(data_dir=Path(sys.argv[1]), port=port)
engine = upgrade(settings)
app = create_app(settings, engine)
def words(): raise RuntimeError("SECRET-WORDS of a vendor")
def values():
    with engine.connect() as c: c.execute(text("insert into nowhere values (:a)"), {"a": "SECRET-VALUE"})
async def task():
    async def lost(): raise ValueError("SECRET-TASK")
    asyncio.get_running_loop().create_task(lost()); await asyncio.sleep(0.05)
    import gc; gc.collect(); return "ok"
def thread():
    def lost(): raise KeyError("SECRET-THREAD")
    t = threading.Thread(target=lost); t.start(); t.join(); return "ok"
for f in (words, values, task, thread):
    app.add_api_route("/" + f.__name__, f); gate.PUBLIC |= {"/" + f.__name__}
def visit():
    for path in ("words", "values", "task", "thread"):
        for _ in range(200):
            try: urllib.request.urlopen(f"http://127.0.0.1:{port}/{path}"); break
            except urllib.error.HTTPError: break
            except OSError: time.sleep(0.05)
    import os, signal; os.kill(os.getpid(), signal.SIGINT)
threading.Thread(target=visit, daemon=True).start()
cli.run_server(app, settings)
"""
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-W", "ignore", "-c", script, str(env[2].data_dir.parent / "served")],
        capture_output=True, text=True, timeout=60,
    )  # fmt: skip
    printed = done.stderr + done.stdout
    assert "SECRET" not in printed, printed
    for kind in ("RuntimeError", "OperationalError", "ValueError", "KeyError"):
        assert kind in printed, printed
    assert re.search(r"RuntimeError at <string>:\d+ words", printed), printed  # where, so that it can be found


def test_a_database_error_never_quotes_the_values(env) -> None:  # noqa: ANN001, F811
    for engine in (env[1], read_only_engine(env[1])):
        with engine.connect() as db, pytest.raises(OperationalError) as caught:
            db.execute(text("insert into nowhere values (:a)"), {"a": "SECRET-VALUE"})
        assert "SECRET-VALUE" not in str(caught.value)


def test_the_log_files_are_private(log_file: Path) -> None:
    assert stat.S_IMODE(log_file.stat().st_mode) == 0o600
    assert stat.S_IMODE(log_file.parent.stat().st_mode) == 0o700


def test_configuring_twice_adds_no_second_handler(env) -> None:  # noqa: ANN001, F811
    logs.configure(env[2].data_dir)
    logs.configure(env[2].data_dir)
    handlers = [h for h in logging.getLogger(logs.LOGGER).handlers if h.__class__.__name__ == "RotatingFileHandler"]
    assert len(handlers) == 1
    for handler in handlers:
        handler.close()
        logging.getLogger(logs.LOGGER).removeHandler(handler)
    logging.getLogger(logs.LOGGER).propagate = True


def test_the_log_is_set_up_when_the_app_serves() -> None:
    assert "logs.configure" in (Path(__file__).parent.parent / "src" / "po_dashboard" / "cli.py").read_text()
    assert create_app  # imported so a broken import fails here too
