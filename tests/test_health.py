# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
"""The health banner, the health page and Home's strip of today's alerts (PD-5.4, NFR-05, DEC-75 (2))."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from po_dashboard.db.base import utcnow
from po_dashboard.db.mail import Mailbox, ScanState
from po_dashboard.scheduler import health
from test_entries_web import po  # noqa: F401
from test_gate import env, new_client, sign_in  # noqa: F401
from test_orders_web import client  # noqa: F401


@pytest.fixture(autouse=True)
def fresh_banner() -> None:
    health.forget()


def mailbox(env, minutes_ago: int | None, error: str | None = None, state: str = "connected") -> None:  # noqa: ANN001
    with Session(env[1]) as db:
        box = Mailbox(address="orders@example.com", provider="folder", state=state)
        db.add(box)
        db.flush()
        when = None if minutes_ago is None else utcnow() - timedelta(minutes=minutes_ago)
        db.add(ScanState(mailbox_id=box.id, folder="inbox", last_attempt=when, last_success=when, last_error=error,
                         failures=3 if error else 0))  # fmt: skip
        db.commit()
    health.forget()


def test_no_mailbox_is_not_a_problem_and_the_page_says_nothing_is_connected(client: TestClient) -> None:
    assert "Mail is not being read normally" not in client.get("/").text
    page = client.get("/system")
    assert page.status_code == 200 and "No mailbox is connected" in page.text


def test_a_recent_scan_shows_no_banner(client: TestClient, env) -> None:  # noqa: ANN001
    mailbox(env, 5)
    assert "Mail is not being read normally" not in client.get("/").text
    assert "being read" in client.get("/system").text


def test_a_scan_older_than_thirty_minutes_raises_the_banner_on_every_page(client: TestClient, env) -> None:  # noqa: ANN001
    mailbox(env, 45)
    for path in ("/", "/orders", "/follow-ups", "/system"):
        page = client.get(path)
        assert "Mail is not being read normally" in page.text and "no successful scan for 45 minutes" in page.text
        assert 'role="alert"' in page.text and 'href="/system"' in page.text


def test_exactly_the_limit_is_still_fine_and_a_mailbox_never_scanned_is_flagged(env) -> None:  # noqa: ANN001
    mailbox(env, 29)
    with Session(env[1]) as db:
        assert health.problems(db) == []
        assert health.problems(db, utcnow() + timedelta(minutes=2)) != []


def test_a_mailbox_never_scanned(client: TestClient, env) -> None:  # noqa: ANN001
    mailbox(env, None)
    assert "no successful scan yet" in client.get("/").text


def test_a_scan_error_is_shown_with_its_fixed_reason_though_the_last_success_is_recent(client: TestClient, env) -> None:  # noqa: ANN001
    mailbox(env, 2, error="could not read the mailbox (TimeoutError)")
    page = client.get("/system")
    assert "could not read the mailbox (TimeoutError)" in page.text and "3 in a row" in page.text
    assert "needs attention" in page.text


def test_a_mailbox_needing_reconnection_says_so_and_a_disconnected_one_is_ignored(client: TestClient, env) -> None:  # noqa: ANN001
    mailbox(env, 1, state="needs_reconnect")
    assert "connect the mailbox again" in client.get("/").text
    with Session(env[1]) as db:
        db.query(Mailbox).update({"state": "disconnected"})
        db.commit()
    health.forget()
    assert "Mail is not being read normally" not in client.get("/").text


def test_a_failure_to_work_it_out_never_stops_a_page(client: TestClient, env, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ANN001
    def broken(_db: Session) -> list[str]:
        raise RuntimeError("boom")

    monkeypatch.setattr(health, "problems", broken)
    assert client.get("/").status_code == 200


def test_home_shows_the_alert_count_and_a_strip_by_rule(client: TestClient, po) -> None:  # noqa: ANN001
    home = client.get("/").text
    assert "Vendor follow-ups to do" in home and "alerts:" in home
    assert "No acknowledgement · 1" in home and 'href="/follow-ups"' in home


def test_the_health_page_needs_a_sign_in(env) -> None:  # noqa: ANN001
    assert new_client(env[0]).get("/system").status_code in (303, 401, 403)


def test_documents_waiting_for_a_missing_sandbox_show_in_the_banner(env, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ANN001
    """DEC-101 (1): with no sandbox nothing is read, and the banner says so instead of staying quiet."""
    from po_dashboard.db.mail import SourceDocument, SourceMessage
    from po_dashboard.intake import worker

    with Session(env[1]) as db:
        box = Mailbox(address="orders@example.com", provider="folder", state="connected")
        db.add(box)
        db.flush()
        message = SourceMessage(
            mailbox_id=box.id, folder="Inbox", content_hash="h", provider_id="m", subject="s", sender="a@b.test",
            raw_path="x", size=1, received_at=utcnow(),
        )  # fmt: skip
        db.add(message)
        db.flush()
        db.add(SourceDocument(
            message_id=message.id, kind="body", filename="b", stored_path="x", content_hash="d", size=1, state="stored",
        ))  # fmt: skip
        db.commit()
        monkeypatch.setattr(worker, "sandbox_present", lambda: False)
        assert any("1 document waiting" in line for line in health.problems(db))
        monkeypatch.setattr(worker, "sandbox_present", lambda: True)
        assert not any("waiting" in line for line in health.problems(db))


def test_documents_waiting_on_the_ai_provider_show_in_the_banner(env, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ANN001
    """§18.6: after its retries, a refused key or the day's token ceiling, the provider's reason is on every page."""
    from po_dashboard.db.mail import Extraction, SourceDocument, SourceMessage
    from po_dashboard.models import llm

    with Session(env[1]) as db:
        box = Mailbox(address="orders@example.com", provider="folder", state="connected")
        db.add(box)
        db.flush()
        message = SourceMessage(
            mailbox_id=box.id, folder="Inbox", content_hash="h", provider_id="m", subject="s", sender="a@b.test",
            raw_path="x", size=1, received_at=utcnow(),
        )  # fmt: skip
        db.add(message)
        db.flush()
        document = SourceDocument(
            message_id=message.id, kind="body", filename="b", stored_path="x", content_hash="d", size=1, state="read",
        )  # fmt: skip
        db.add(document)
        db.flush()
        db.add(Extraction(document_id=document.id, model="claude-sonnet-5-5", prompt_version=1, schema_version=1,
                          state="queued"))  # fmt: skip
        db.commit()
        monkeypatch.setattr(llm, "_waiting", None)
        assert not any("waiting:" in line and "AI provider" in line for line in health.problems(db))
        monkeypatch.setattr(llm, "_waiting", "the AI provider's daily token limit is reached; reading resumes tomorrow")
        assert "1 document waiting: the AI provider's daily token limit is reached; reading resumes tomorrow." in (
            health.problems(db)
        )
