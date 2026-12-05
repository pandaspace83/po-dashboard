"""The support bundle holds counts and fixed words only, and the watch's verdict is plain code (GL-5, TC-OPS-20)."""

from __future__ import annotations

import io
import json
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from po_dashboard.config import Settings
from po_dashboard.db.base import utcnow
from po_dashboard.db.mail import Extraction, Mailbox, ScanState, SourceDocument, SourceMessage
from po_dashboard.db.migrate import upgrade
from po_dashboard.ops import support

MARKERS = (
    "ZZ-SUBJECT-MARK",
    "ZZ-SENDER-MARK",
    "ZZ-FILE-MARK",
    "ZZ-ANSWER-MARK",
    "zz.mailbox.mark",
    "ZZ-SECRET",
)


def _world(tmp_path: Path) -> tuple[Settings, object]:
    settings = Settings(data_dir=tmp_path)
    engine = upgrade(settings)
    with Session(engine) as db:
        box = Mailbox(address="zz.mailbox.mark@client.example", provider="graph", state="connected")
        db.add(box)
        db.flush()
        when = utcnow() - timedelta(minutes=4)
        db.add(ScanState(mailbox_id=box.id, folder="inbox", last_attempt=when, last_success=when, failures=0))
        message = SourceMessage(
            mailbox_id=box.id, folder="Inbox", content_hash="h", provider_id="m", subject="ZZ-SUBJECT-MARK",
            sender="ZZ-SENDER-MARK@vendor.example", raw_path="x", size=1, received_at=utcnow(),
        )  # fmt: skip
        db.add(message)
        db.flush()
        document = SourceDocument(
            message_id=message.id, kind="pdf", filename="ZZ-FILE-MARK.pdf", stored_path="x", content_hash="d", size=1,
            state="read",
        )  # fmt: skip
        db.add(document)
        db.flush()
        db.add(Extraction(
            document_id=document.id, model="m", prompt_version=1, schema_version=1, state="failed",
            answer="ZZ-ANSWER-MARK", finished_at=utcnow(), seconds=2.5, prompt_tokens=100, reply_tokens=20,
            retries=1, last_error="a fixed reason",
        ))  # fmt: skip
        db.commit()
    (tmp_path / "logs").mkdir()
    # the log holds ids and counts by design (test_logging); an address that slipped into it must still be masked
    (tmp_path / "logs" / "app.log").write_text("line one\nZZ-LOG-MARK mail to zz.mailbox.mark@client.example done\n")
    return settings, engine


def test_the_bundle_has_counts_and_no_text_from_any_document_address_or_secret(tmp_path: Path) -> None:
    settings, engine = _world(tmp_path)
    secrets = tmp_path / "secrets"
    secrets.mkdir()
    (secrets / "anthropic-api-key").write_text("ZZ-SECRET-KEY")
    got = support.bundle(settings, engine)  # type: ignore[arg-type]
    text = json.dumps(got)
    for marker in MARKERS:
        assert marker not in text, marker
    assert got["documents"] == {"read": 1} and got["extractions"] == {"failed": 1}
    assert got["failed_last_24h"] == 1
    assert got["model_calls_7d"]["calls"] == 1 and got["model_calls_7d"]["retries"] == 1
    assert got["mailboxes"] == [
        {"provider": "graph", "state": "connected", "minutes_since_success": 4, "failures": 0, "error": None}
    ]
    assert any("<address>" in line for line in got["log_tail"])  # an address in a log line is masked, not dropped
    assert set(got["disk"]) == {"free_gb", "free_percent"}


def _healthy() -> dict:
    return {
        "app_version": "0.0.1", "made_at": "now", "profile": "pilot", "daily_token_limit": 1000, "tokens_today": 100,
        "mailboxes": [{"state": "connected", "minutes_since_success": 3, "failures": 0, "error": None}],
        "reader_sandbox": True, "backup": {"configured": True, "hours_since_success": 5},
        "disk": {"free_percent": 60}, "failed_last_24h": 0, "extractions": {}, "banner": [],
    }  # fmt: skip


def _levels(found: dict) -> list[str]:
    return [level for level, _ in support.judge(found)]


def test_a_healthy_pilot_has_nothing_red_or_amber() -> None:
    assert set(_levels(_healthy())) == {"ok"}


@pytest.mark.parametrize(
    ("change", "level", "words"),
    [
        (lambda f: f["mailboxes"][0].update(minutes_since_success=45), "red", "45 minutes"),
        (lambda f: f["mailboxes"][0].update(state="needs_reconnect"), "red", "needs_reconnect"),
        (lambda f: f.update(reader_sandbox=False), "red", "safe reader"),
        (lambda f: f["backup"].update(hours_since_success=40), "red", "40 hours"),
        (lambda f: f["backup"].update(hours_since_success=None), "red", "ever succeeded"),
        (lambda f: f["backup"].update(configured=False), "red", "not set up"),
        (lambda f: f["disk"].update(free_percent=8), "red", "8% of the disk"),
        (lambda f: f["disk"].update(free_percent=15), "amber", "15% of the disk"),
        (lambda f: f.update(tokens_today=850), "amber", "85%"),
        (lambda f: f.update(tokens_today=1000), "red", "100%"),
        (lambda f: f.update(failed_last_24h=9), "amber", "9 documents failed"),
        (lambda f: f.update(banner=["something"]), "amber", "something"),
    ],
)
def test_each_trouble_is_named_in_words_at_the_right_level(change, level: str, words: str) -> None:  # noqa: ANN001
    found = _healthy()
    change(found)
    assert any(lv == level and words in text for lv, text in support.judge(found)), support.judge(found)


def test_the_verdict_exits_1_only_when_something_is_red() -> None:
    out = io.StringIO()
    assert support.judge_main(json.dumps(_healthy()), out) == 0
    assert "OK" in out.getvalue()
    bad = _healthy()
    bad["reader_sandbox"] = False
    out = io.StringIO()
    assert support.judge_main(json.dumps(bad), out) == 1
    assert out.getvalue().splitlines()[0].startswith("RED")
    assert support.judge_main("not json", io.StringIO()) == 1


def test_the_command_writes_the_bundle_to_a_file(tmp_path: Path) -> None:
    settings, engine = _world(tmp_path)
    target = tmp_path / "out.json"
    support.write(settings, engine, target)  # type: ignore[arg-type]
    assert json.loads(target.read_text())["profile"] == "local"
