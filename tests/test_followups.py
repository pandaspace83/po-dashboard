# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
"""The Follow-ups queue and its actions (PD-5.2, REQ-FU-02, DEC-75 (3), (6), (7) and (9))."""

from __future__ import annotations

import re
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.db.alerts import Alert
from po_dashboard.db.models import AuditLog
from po_dashboard.ledger import followups
from po_dashboard.rules import alerts
from test_entries_web import NONE, ack, po  # noqa: F401
from test_gate import ORIGIN, env, new_client, post, sign_in  # noqa: F401
from test_orders_web import client, make_vendor, order_form, place  # noqa: F401

TODAY = date.today()


def the_alert(env, rule: str = "no_ack") -> Alert:  # noqa: ANN001
    with Session(env[1]) as db:
        return db.scalars(select(Alert).where(Alert.rule == rule)).one()


def act(client: TestClient, env, action: str, view: str = "open", **fields: str):  # noqa: ANN001, ANN201
    row = the_alert(env)
    return post(client, f"/follow-ups/{row.id}/{action}", {"version": str(row.version), "view": view, **fields})


def audited(env, action: str) -> list[AuditLog]:  # noqa: ANN001
    with Session(env[1]) as db:
        return list(db.scalars(select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.id)))


# ---- the pure parts


def test_business_days_skip_weekends_only() -> None:
    friday = date(2026, 11, 6)
    assert followups.add_business_days(friday, 0) == friday
    assert followups.add_business_days(friday, 1) == date(2026, 11, 9)
    assert followups.add_business_days(friday, 5) == date(2026, 11, 13)
    assert followups.add_business_days(date(2026, 11, 7), 1) == date(2026, 11, 9)  # from a Saturday


# ---- the screen


def test_the_queue_shows_the_alert_with_its_draft_and_the_tabs_count(client: TestClient, env, po) -> None:  # noqa: ANN001
    page = client.get("/follow-ups")
    assert page.status_code == 200 and "No acknowledgement" in page.text and "whole PO" in page.text
    assert f"/reports/draft/{po[0]}/1" in page.text  # a whole-PO alert reaches the draft of its first waiting line
    assert re.search(r"To do <span class=\"pill\">1</span>", page.text)
    assert 'aria-current="page"' in page.text
    assert "No alerts in this view" in client.get("/follow-ups?view=dismissed").text
    assert client.get("/follow-ups?view=nonsense").status_code == 200  # an unknown tab is the first tab


def test_a_stranger_is_sent_to_sign_in(env) -> None:  # noqa: ANN001
    anonymous = new_client(env[0])
    assert anonymous.get("/follow-ups", headers=ORIGIN).status_code in (303, 401, 403)


# ---- the actions


def test_contacted_needs_a_note_then_is_quiet_five_business_days_and_audited(client: TestClient, env, po) -> None:  # noqa: ANN001
    refused = act(client, env, "contacted", note="  ")
    assert refused.status_code == 400 and "Write a note" in refused.text and the_alert(env).state == "open"
    done = act(client, env, "contacted", note="Spoke to Sam;   he will confirm   tomorrow")
    assert done.status_code == 303 and done.headers["location"] == "/follow-ups?view=open"
    row = the_alert(env)
    assert row.state == "contacted" and row.note == "Spoke to Sam; he will confirm tomorrow"
    assert row.quiet_until == followups.add_business_days(TODAY, 5)
    (entry,) = audited(env, "alert.contacted")
    assert entry.object == f"alert:{row.id}" and entry.user_id is not None and "Spoke to Sam" in (entry.after or "")
    waiting = client.get("/follow-ups?view=quiet").text
    assert "Spoke to Sam" in waiting and "Reopen" in waiting
    assert "No vendor follow-ups are waiting" in client.get("/follow-ups").text


def test_the_note_has_a_limit(client: TestClient, env, po) -> None:  # noqa: ANN001
    assert act(client, env, "contacted", note="x" * 501).status_code == 400
    assert the_alert(env).state == "open"


def test_snooze_needs_a_future_day_within_a_year(client: TestClient, env, po) -> None:  # noqa: ANN001
    too_far = (TODAY + timedelta(days=366)).isoformat()
    for bad in ("", TODAY.isoformat(), (TODAY - timedelta(days=1)).isoformat(), too_far):
        assert act(client, env, "snooze", until=bad).status_code == 400
    assert act(client, env, "snooze", until="not-a-date").status_code == 400
    assert the_alert(env).state == "open"
    day = TODAY + timedelta(days=3)
    assert act(client, env, "snooze", until=day.isoformat()).status_code == 303
    row = the_alert(env)
    assert (row.state, row.quiet_until) == ("snoozed", day)
    assert len(audited(env, "alert.snooze")) == 1


def test_dismiss_then_reopen_and_the_engine_keeps_a_dismissed_alert_quiet(client: TestClient, env, po) -> None:  # noqa: ANN001
    assert act(client, env, "dismiss").status_code == 303
    assert the_alert(env).state == "dismissed"
    with Session(env[1]) as db:
        alerts.refresh(db)
        db.commit()
    assert the_alert(env).state == "dismissed"  # nothing the alert rests on has changed
    assert "Reopen" in client.get("/follow-ups?view=dismissed").text
    assert act(client, env, "reopen", view="dismissed").status_code == 303
    assert the_alert(env).state == "open"
    assert act(client, env, "reopen").status_code == 400  # already open
    assert [e.action for e in audited(env, "alert.dismiss") + audited(env, "alert.reopen")] == [
        "alert.dismiss",
        "alert.reopen",
    ]


def test_a_dismissed_alert_comes_back_when_what_it_rests_on_changes(client: TestClient, env, po) -> None:  # noqa: ANN001
    act(client, env, "dismiss")
    with Session(env[1]) as db:  # the PO's date sent moves: the fact the no-acknowledgement alert rests on
        row = db.scalars(select(Alert)).one()
        row.basis = "2000-01-01"
        db.commit()
        alerts.refresh(db)
        db.commit()
    assert the_alert(env).state == "open"


def test_a_stale_form_is_refused_and_changes_nothing(client: TestClient, env, po) -> None:  # noqa: ANN001
    row = the_alert(env)
    stale = post(client, f"/follow-ups/{row.id}/dismiss", {"version": str(row.version + 7)})
    assert stale.status_code == 400 and "Reload the page" in stale.text
    assert the_alert(env).state == "open" and audited(env, "alert.dismiss") == []


def test_a_cleared_alert_cannot_be_acted_on_and_an_unknown_one_is_a_404(client: TestClient, env, po) -> None:  # noqa: ANN001
    row = the_alert(env)
    assert post(client, "/follow-ups/99999/dismiss", {"version": "1"}).status_code == 404
    post(client, f"/orders/{po[0]}/ack", ack(po, [("", "", "2099-01-01"), ("", "", "2099-01-01")]))
    assert the_alert(env).state == "cleared"
    refused = post(client, f"/follow-ups/{row.id}/dismiss", {"version": str(the_alert(env).version)})
    assert refused.status_code == 400 and "cleared by itself" in refused.text
    assert post(client, f"/follow-ups/{row.id}/explode", {"version": "1"}).status_code == 400


def test_the_actions_need_the_csrf_token(client: TestClient, env, po) -> None:  # noqa: ANN001
    row = the_alert(env)
    sent = client.post(f"/follow-ups/{row.id}/dismiss", data={"version": str(row.version)}, headers=ORIGIN)
    assert sent.status_code == 403 and the_alert(env).state == "open"


def test_every_signed_in_person_can_act(env, client: TestClient, po) -> None:  # noqa: ANN001
    boss = new_client(env[0])
    assert sign_in(boss, "boss@example.com").status_code == 303
    assert act(boss, env, "dismiss").status_code == 303  # DEC-75 (6): the admin and the buyer see the same queue
    assert the_alert(env).state == "dismissed"


@pytest.mark.parametrize("text", ["<script>alert(1)</script>", "a & b <b>bold</b>"])
def test_a_note_is_shown_as_text_never_as_markup(client: TestClient, env, po, text: str) -> None:  # noqa: ANN001
    act(client, env, "contacted", note=text)
    page = client.get("/follow-ups?view=quiet").text
    assert text not in page and "&lt;" in page
