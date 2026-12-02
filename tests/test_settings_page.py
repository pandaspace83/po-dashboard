"""The admin Settings page for the follow-up thresholds (PD-5.1b, DEC-75 (4))."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from po_dashboard.db.models import AuditLog
from po_dashboard.ledger import thresholds
from test_gate import ORIGIN, env, new_client, post, sign_in  # noqa: F401
from test_orders_web import client  # noqa: F401


@pytest.fixture
def boss(env) -> TestClient:  # noqa: ANN001
    admin = new_client(env[0])
    assert sign_in(admin, "boss@example.com").status_code == 303
    return admin


def audited(env) -> list[AuditLog]:  # noqa: ANN001
    with Session(env[1]) as db:
        return list(db.scalars(select(AuditLog).where(AuditLog.action == "setting.update").order_by(AuditLog.id)))


def loaded(env) -> thresholds.Thresholds:  # noqa: ANN001
    with Session(env[1]) as db:
        return thresholds.load(db)


def form(**changes: str) -> dict[str, str]:
    base = {name: str(getattr(thresholds.DEFAULTS, name)) for name in thresholds.NAMES}
    return {**base, **changes}


def test_the_page_shows_the_defaults_and_the_cursor_starts_in_the_first_box(boss: TestClient) -> None:
    page = boss.get("/admin/settings")
    assert page.status_code == 200 and page.text.count(" autofocus") == 1
    assert 'name="no_ack_business_days" type="text" inputmode="numeric"' in page.text and 'value="2"' in page.text


def test_a_buyer_and_a_stranger_are_refused(env, client: TestClient) -> None:  # noqa: ANN001
    assert client.get("/admin/settings").status_code == 403
    assert post(client, "/admin/settings", form(overdue_grace_days="9")).status_code == 403
    assert loaded(env) == thresholds.DEFAULTS
    anonymous = new_client(env[0])
    assert anonymous.get("/admin/settings", headers=ORIGIN).status_code in (303, 401, 403)


def test_a_change_is_saved_audited_with_before_and_after_and_applies_at_once(boss: TestClient, env) -> None:  # noqa: ANN001
    sent = post(boss, "/admin/settings", form(overdue_grace_days="4", due_soon_days="7"))
    assert sent.status_code == 303 and sent.headers["location"] == "/admin/settings?saved=1"
    assert loaded(env).overdue_grace_days == 4 and loaded(env).due_soon_days == 7
    rows = audited(env)
    assert {(r.object, r.before, r.after) for r in rows} == {
        ("alerts.due_soon_days", "3", "7"),
        ("alerts.overdue_grace_days", "1", "4"),
    }
    assert all(r.user_id is not None for r in rows)
    shown = boss.get("/admin/settings?saved=1")
    assert 'value="4"' in shown.text and 'value="7"' in shown.text and "Saved." in shown.text


def test_saving_without_a_change_writes_nothing(boss: TestClient, env) -> None:  # noqa: ANN001
    assert post(boss, "/admin/settings", form()).status_code == 303
    assert audited(env) == []
    with Session(env[1]) as db:
        assert db.execute(text("select count(*) from setting where key like 'alerts.%'")).scalar() == 0


@pytest.mark.parametrize("bad", ["", "-1", "1.5", "abc", "366", "1e2", "٣", " "])
def test_a_bad_number_saves_nothing_and_says_which_box(boss: TestClient, env, bad: str) -> None:  # noqa: ANN001
    sent = post(boss, "/admin/settings", form(overdue_grace_days="9", due_soon_days=bad))
    assert sent.status_code == 400 and "Nothing was saved" in sent.text
    assert "Enter a whole number from 0 to 365." in sent.text
    assert loaded(env) == thresholds.DEFAULTS and audited(env) == []  # the good box was not saved either


def test_zero_and_the_largest_are_allowed(boss: TestClient, env) -> None:  # noqa: ANN001
    assert post(boss, "/admin/settings", form(overdue_grace_days="0", no_ack_business_days="365")).status_code == 303
    assert (loaded(env).overdue_grace_days, loaded(env).no_ack_business_days) == (0, 365)


def test_a_post_without_the_csrf_token_is_refused(boss: TestClient, env) -> None:  # noqa: ANN001
    assert boss.post("/admin/settings", data=form(overdue_grace_days="9"), headers=ORIGIN).status_code == 403
    assert loaded(env) == thresholds.DEFAULTS


# ---- who may forward vendor mail (DEC-82)


def test_company_domains_are_saved_lower_case_audited_and_shown_again(boss: TestClient, env) -> None:  # noqa: ANN001
    sent = post(boss, "/admin/settings/domains", {"domains": " racecorp.example; example.org,racecorp.example "})
    assert sent.status_code == 303 and sent.headers["location"] == "/admin/settings?domains=1"
    with Session(env[1]) as db:
        assert db.execute(text("select value from setting where key = 'company_domains'")).scalar_one() == (
            "example.org, racecorp.example"
        )
    assert [(r.object, r.after) for r in audited(env)] == [("company_domains", '"example.org, racecorp.example"')]
    page = boss.get("/admin/settings?domains=1")
    assert 'value="example.org, racecorp.example"' in page.text and "Saved." in page.text
    body = page.text.split("<body", 1)[1]  # in the page itself, not in its title
    assert "Company email domains" in body and "Save domains" in body


def test_a_public_mailbox_domain_or_a_bad_domain_is_refused_and_nothing_is_saved(boss: TestClient, env) -> None:  # noqa: ANN001
    for bad in ("gmail.com", "not a domain", "racecorp.example, outlook.com"):
        refused = post(boss, "/admin/settings/domains", {"domains": bad})
        assert refused.status_code == 400 and "is not a company domain" in refused.text, bad
    assert audited(env) == []


def test_a_buyer_cannot_change_who_may_forward(env, client: TestClient) -> None:  # noqa: ANN001
    assert post(client, "/admin/settings/domains", {"domains": "example.org"}).status_code == 403


def test_read_only_unread_mail_is_saved_audited_and_shown_again(boss: TestClient, env) -> None:  # noqa: ANN001
    assert 'name="unread_only" value="1" checked' not in boss.get("/admin/settings").text
    sent = post(boss, "/admin/settings/unread", {"unread_only": "1"})
    assert sent.status_code == 303 and sent.headers["location"] == "/admin/settings?unread=1"
    assert [(r.object, r.after) for r in audited(env)] == [("unread_only", '"1"')]
    page = boss.get("/admin/settings?unread=1")
    assert 'value="1" checked' in page.text and "Saved." in page.text
    post(boss, "/admin/settings/unread", {})
    assert 'name="unread_only" value="1" checked' not in boss.get("/admin/settings").text


def test_a_buyer_cannot_change_read_only_unread(env, client: TestClient) -> None:  # noqa: ANN001
    assert post(client, "/admin/settings/unread", {"unread_only": "1"}).status_code == 403
