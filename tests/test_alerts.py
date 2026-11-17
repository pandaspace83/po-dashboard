# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
"""The rules engine (PD-5.1, ARCHITECTURE §8, DEC-75): one test per rule and per clear condition, the one late test
shared with Open items, what brings an alert back, the thresholds, and when the engine runs.

November 2026: Monday the 2nd, the 9th and the 16th; the 7th and 8th, 14th and 15th are a weekend."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterator
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from po_dashboard.config import Settings
from po_dashboard.db.alerts import Alert
from po_dashboard.db.ledger import POLine, PurchaseOrder, Vendor
from po_dashboard.db.migrate import upgrade
from po_dashboard.ledger import closing, events, orders, reports, thresholds
from po_dashboard.ledger.expected import Grace, expectation
from po_dashboard.rules import alerts
from po_dashboard.scheduler import loop
from test_accept import accept
from test_entries_web import NONE, ack, po  # noqa: F401
from test_gate import env, post  # noqa: F401
from test_intake import db  # noqa: F401
from test_matching import line, world  # noqa: F401
from test_orders_web import client, make_vendor, order_form, place  # noqa: F401
from test_review import good, read, store  # noqa: F401

D = Decimal
SENT = "2026-11-02"  # a Monday


@pytest.fixture
def book(tmp_path: Path) -> Iterator[Session]:
    """An empty ledger, for the rules on their own."""
    engine = upgrade(Settings(data_dir=tmp_path / "ledger"))
    with Session(engine) as session:
        yield session
    engine.dispose()


def order(
    book: Session, number: str = "PO-1", sent: str | None = SENT, lines: int = 2
) -> tuple[PurchaseOrder, list[int]]:
    vendor = book.scalar(select(Vendor).where(Vendor.name == "Acme"))
    if vendor is None:
        vendor = Vendor(name="Acme")
        book.add(vendor)
        book.flush()
    made = orders.create_po(
        book, po_number=number, vendor_id=vendor.id, currency="USD", date_sent=sent, buyer=None,
        lines=[orders.LineInput(item=f"Part {n}", quantity=D("10"), unit="EA", unit_price=D("2"), line_no=n)
               for n in range(1, lines + 1)],
    )  # fmt: skip
    book.flush()
    ids = list(book.scalars(select(POLine.id).where(POLine.po_id == made.id).order_by(POLine.line_no)))
    return made, ids


def promise(book: Session, made: PurchaseOrder, line_id: int, when: str | None, qty: str | None = None) -> None:
    confirmed = D(qty) if qty is not None else None
    events.record_ack(
        book, made, [events.AckInput(line_id, confirmed, None, date.fromisoformat(when) if when else None)]
    )


def ship(book: Session, made: PurchaseOrder, line_id: int, qty: str, eta: str) -> None:
    events.record_shipment(book, made, [events.ShipLineInput(line_id, D(qty))], eta=eta)


def bill(book: Session, made: PurchaseOrder, line_id: int, qty: str, number: str) -> None:
    events.record_invoice(book, made, [events.InvoiceLineInput(line_id, D(qty), D("2"))], invoice_number=number)


def run(book: Session, today: str) -> alerts.Outcome:
    outcome = alerts.refresh(book, date.fromisoformat(today))
    book.commit()
    return outcome


def live(book: Session, rule: str | None = None) -> dict[tuple[str, int | None], str]:
    """The alerts not cleared: (rule, line id) -> state. A PO-wide alert has no line."""
    query = select(Alert).where(Alert.state != "cleared")
    if rule is not None:
        query = query.where(Alert.rule == rule)
    return {(row.rule, row.po_line_id): row.state for row in book.scalars(query)}


def one(book: Session, rule: str) -> Alert:
    return book.scalars(select(Alert).where(Alert.rule == rule)).one()


# ---- no_ack: one alert per PO


def test_no_ack_is_raised_once_for_the_po_after_two_business_days(book: Session) -> None:
    order(book)
    run(book, "2026-11-04")  # two business days on: not yet
    assert live(book) == {}
    run(book, "2026-11-05")
    assert live(book) == {("no_ack", None): "open"}  # two lines waiting, one alert for the PO
    assert one(book, "no_ack").basis == SENT


def test_no_ack_clears_only_when_no_line_is_still_waiting(book: Session) -> None:
    made, (first, second) = order(book)
    run(book, "2026-11-05")
    promise(book, made, first, "2026-11-30")
    run(book, "2026-11-05")
    assert live(book, "no_ack") == {("no_ack", None): "open"}  # line 2 is still waiting
    promise(book, made, second, "2026-11-30")
    outcome = run(book, "2026-11-05")
    assert live(book, "no_ack") == {} and outcome.cleared == 1 and one(book, "no_ack").cleared_at is not None


def test_a_po_with_no_date_sent_never_waits_for_an_acknowledgement(book: Session) -> None:
    order(book, sent=None)
    run(book, "2026-12-31")
    assert live(book) == {}


# ---- overdue: late against the promised date, past its grace


def test_overdue_waits_out_the_grace_and_open_items_says_late_at_the_same_moment(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-10")
    for today, late in (("2026-11-10", False), ("2026-11-11", False), ("2026-11-12", True)):
        run(book, today)
        item = next(i for i in reports.open_items(book, date.fromisoformat(today)) if i.line_id == first)
        assert item.expectation.late is late and (("overdue", first) in live(book)) is late, today
    assert item.expectation.days_late == 2 and one(book, "overdue").basis == "2026-11-10"  # counted from the date


def test_overdue_clears_when_a_shipment_estimate_takes_over(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-10")
    run(book, "2026-11-12")
    ship(book, made, first, "4", "2026-11-20")
    run(book, "2026-11-12")
    assert ("overdue", first) not in live(book) and ("shipment_late", first) not in live(book)


def test_overdue_clears_when_a_full_invoice_closes_the_line(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-10")
    run(book, "2026-11-12")
    bill(book, made, first, "10", "INV-1")
    run(book, "2026-11-12")
    assert ("overdue", first) not in live(book)


def test_the_requested_date_is_never_used_for_lateness(book: Session) -> None:
    made, (first, _) = order(book)
    book.get(POLine, first).requested_date = date(2026, 11, 3)  # type: ignore[union-attr]
    promise(book, made, first, None)  # acknowledged with no date
    run(book, "2026-11-30")
    found = live(book)
    assert ("overdue", first) not in found and found[("unconfirmed_balance", first)] == "open"


# ---- shipment_late: late against the latest shipment estimate


def test_shipment_late_waits_two_days_after_the_estimate(book: Session) -> None:
    made, (first, _) = order(book)
    ship(book, made, first, "10", "2026-11-10")
    run(book, "2026-11-12")
    assert ("shipment_late", first) not in live(book)
    run(book, "2026-11-13")
    assert live(book, "shipment_late") == {("shipment_late", first): "open"}
    assert one(book, "shipment_late").basis == "2026-11-10"


def test_shipment_late_stays_after_a_partial_invoice_and_clears_with_a_full_one(book: Session) -> None:
    made, (first, _) = order(book)
    ship(book, made, first, "10", "2026-11-10")
    run(book, "2026-11-13")
    bill(book, made, first, "4", "INV-1")
    run(book, "2026-11-13")
    assert ("shipment_late", first) in live(book)  # a partial invoice does not close the line
    bill(book, made, first, "6", "INV-2")
    run(book, "2026-11-13")
    assert ("shipment_late", first) not in live(book)  # the full quantity is invoiced: closed (DEC-36)


def test_shipment_late_clears_when_the_line_is_closed_by_hand(book: Session) -> None:
    made, (first, _) = order(book)
    ship(book, made, first, "10", "2026-11-10")
    run(book, "2026-11-13")
    closing.close_lines(book, made, {first: "received"}, "Arrived, checked by hand")
    run(book, "2026-11-13")
    assert ("shipment_late", first) not in live(book)


# ---- date_slip


def test_date_slip_is_raised_when_a_promised_date_moves_later(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-20")
    run(book, "2026-11-05")
    assert ("date_slip", first) not in live(book)
    promise(book, made, first, "2026-11-25")
    run(book, "2026-11-05")
    assert one(book, "date_slip").basis == "2026-11-25" and live(book, "date_slip") == {("date_slip", first): "open"}


def test_an_earlier_date_is_not_a_slip_and_a_slip_clears_when_the_line_closes(book: Session) -> None:
    made, (first, second) = order(book)
    promise(book, made, first, "2026-11-25")
    promise(book, made, first, "2026-11-20")  # earlier: good news
    promise(book, made, second, "2026-11-20")
    promise(book, made, second, "2026-11-27")
    run(book, "2026-11-05")
    assert set(live(book, "date_slip")) == {("date_slip", second)}
    bill(book, made, second, "10", "INV-1")
    run(book, "2026-11-05")
    assert live(book, "date_slip") == {}


# ---- unconfirmed_balance: a different quantity, or no date


def test_unconfirmed_balance_for_a_different_quantity_and_for_no_date(book: Session) -> None:
    made, (first, second) = order(book)
    promise(book, made, first, "2026-11-30", qty="6")
    promise(book, made, second, None)
    run(book, "2026-11-05")
    bases = {
        row.po_line_id: row.basis for row in book.scalars(select(Alert).where(Alert.rule == "unconfirmed_balance"))
    }
    assert bases == {first: "confirmed 6 of 10", second: "no date"}


def test_unconfirmed_balance_clears_when_the_vendor_confirms_in_full_with_a_date(book: Session) -> None:
    made, (first, second) = order(book)
    promise(book, made, first, "2026-11-30", qty="0")
    promise(book, made, second, None)
    run(book, "2026-11-05")
    promise(book, made, first, "2026-11-30", qty="10")
    promise(book, made, second, "2026-11-30")
    run(book, "2026-11-05")
    assert live(book, "unconfirmed_balance") == {}


def test_unconfirmed_balance_clears_when_a_short_line_is_closed_by_hand(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-30", qty="6")
    run(book, "2026-11-05")
    closing.close_lines(book, made, {first: "short"}, "Vendor can only supply 6; PO updated")
    run(book, "2026-11-05")
    assert live(book, "unconfirmed_balance") == {}


# ---- due_soon


def test_due_soon_three_days_ahead_while_nothing_has_shipped(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-20")
    run(book, "2026-11-16")
    assert ("due_soon", first) not in live(book)
    run(book, "2026-11-17")
    assert one(book, "due_soon").basis == "2026-11-20" and ("due_soon", first) in live(book)


def test_due_soon_clears_when_something_ships(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-20")
    run(book, "2026-11-17")
    ship(book, made, first, "2", "2026-11-19")
    run(book, "2026-11-17")
    assert ("due_soon", first) not in live(book)


def test_due_soon_hands_over_to_overdue_once_the_line_is_late(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-20")
    run(book, "2026-11-21")  # inside the grace: still a nudge
    assert ("due_soon", first) in live(book) and ("overdue", first) not in live(book)
    run(book, "2026-11-22")
    assert ("due_soon", first) not in live(book) and ("overdue", first) in live(book)


# ---- the engine: one row per condition, and what brings an alert back (DEC-75 (9))


def test_running_again_changes_nothing_and_the_database_refuses_a_second_row(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-10", qty="6")
    first_run = run(book, "2026-11-12")
    assert first_run.raised == 3 and first_run.open == 3  # no_ack for line 2, overdue and unconfirmed for line 1
    again = run(book, "2026-11-12")
    assert not again.changed and again.open == 3 and len(book.scalars(select(Alert)).all()) == 3
    seen = one(book, "overdue").first_seen
    for rule, line_id in (("no_ack", None), ("overdue", first)):
        book.add(Alert(rule=rule, po_id=made.id, po_line_id=line_id, state="open", basis="x", first_seen=seen,
                       last_changed=seen))  # fmt: skip
        with pytest.raises(IntegrityError):
            book.flush()
        book.rollback()


def test_a_snoozed_or_contacted_alert_comes_back_on_its_day(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-10")
    run(book, "2026-11-12")
    late = one(book, "overdue")
    late.state, late.quiet_until = "snoozed", date(2026, 11, 19)
    book.commit()
    assert run(book, "2026-11-18").reopened == 0 and live(book, "overdue") == {("overdue", first): "snoozed"}
    assert run(book, "2026-11-19").reopened == 1 and live(book, "overdue") == {("overdue", first): "open"}
    late.state, late.quiet_until = "contacted", date(2026, 11, 26)
    book.commit()
    run(book, "2026-11-25")
    assert live(book, "overdue") == {("overdue", first): "contacted"}


def test_a_dismissed_alert_stays_dismissed_until_what_it_rests_on_changes(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-20")
    promise(book, made, first, "2026-11-25")
    run(book, "2026-11-05")
    one(book, "date_slip").state = "dismissed"
    book.commit()
    ship(book, made, first, "2", "2026-11-24")  # an entry on the line that does not touch the slip
    run(book, "2026-11-05")
    assert live(book, "date_slip") == {("date_slip", first): "dismissed"}
    promise(book, made, first, "2026-12-04")  # it slipped again
    outcome = run(book, "2026-11-05")
    assert live(book, "date_slip") == {("date_slip", first): "open"} and outcome.reopened == 1
    assert one(book, "date_slip").basis == "2026-12-04"


def test_a_contacted_alert_comes_back_at_once_when_its_date_changes(book: Session) -> None:
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-10")
    run(book, "2026-11-12")
    late = one(book, "overdue")
    late.state, late.quiet_until = "contacted", date(2026, 11, 19)
    book.commit()
    promise(book, made, first, "2026-11-11")  # the vendor answered with a date that has also passed
    run(book, "2026-11-13")
    assert live(book, "overdue") == {("overdue", first): "open"} and late.quiet_until is None


def test_a_cleared_alert_opens_again_as_new_when_its_condition_returns(book: Session) -> None:
    made, (first, _) = order(book)
    ship(book, made, first, "10", "2026-11-10")
    run(book, "2026-11-13")
    raised_at = one(book, "shipment_late").first_seen
    ship(book, made, first, "1", "2026-11-20")  # a later estimate: no longer late
    run(book, "2026-11-13")
    assert one(book, "shipment_late").state == "cleared"
    outcome = run(book, "2026-11-23")  # the new estimate has passed too
    row = one(book, "shipment_late")
    assert (row.state, row.basis, row.cleared_at, outcome.raised) == ("open", "2026-11-20", None, 1)
    assert row.first_seen >= raised_at and len(book.scalars(select(Alert)).all()) == 2  # with line 2's no_ack


def test_alerts_and_open_items_name_the_same_lines(book: Session) -> None:
    made, (a, b, c, d) = order(book, lines=4)
    other, (e, _) = order(book, "PO-2", sent="2026-11-11")
    promise(book, made, a, "2026-11-10")
    ship(book, made, b, "10", "2026-11-09")
    promise(book, made, c, "2026-11-20")
    promise(book, made, c, "2026-11-23", qty="8")
    promise(book, other, e, "2026-11-18")
    today = date(2026, 11, 16)
    run(book, "2026-11-16")
    items = reports.open_items(book, today)
    found = live(book)
    assert {i.line_id for i in items if i.expectation.late} == {
        line for rule, line in found if rule in ("overdue", "shipment_late")
    }  # fmt: skip
    assert {i.line_id for i in items if i.slipped} == {line for rule, line in found if rule == "date_slip"}
    assert {i.po_id for i in items if i.no_ack} == {
        row.po_id for row in book.scalars(select(Alert).where(Alert.rule == "no_ack", Alert.state == "open"))
    }  # PO-1 (line 4 still waiting), and PO-2 (line 2, sent 11-11)
    assert d not in {line for _, line in found if line is not None}


# ---- the thresholds are settings (DEC-75 (4))


def setting(book: Session, name: str, value: str) -> None:
    book.execute(text("insert or replace into setting (key, value, updated_at) values (:k, :v, '2026-11-16 00:00:00')"),
                 {"k": thresholds.key(name), "v": value})  # fmt: skip


def test_the_defaults_are_dec_22s_and_a_setting_row_changes_the_page_and_the_alert_together(book: Session) -> None:
    assert thresholds.load(book) == thresholds.Thresholds(2, 1, 2, 3, 5)
    made, (first, _) = order(book)
    promise(book, made, first, "2026-11-10")
    setting(book, "overdue_grace_days", "0")
    run(book, "2026-11-11")
    item = next(i for i in reports.open_items(book, date(2026, 11, 11)) if i.line_id == first)
    assert item.expectation.days_late == 1 and ("overdue", first) in live(book)
    setting(book, "no_ack_business_days", "10")
    run(book, "2026-11-11")
    assert ("no_ack", None) not in live(book)


@pytest.mark.parametrize("value", ["abc", "-1", "1.5", "366", "", "٣"])
def test_a_damaged_setting_falls_back_to_the_default(book: Session, value: str) -> None:
    setting(book, "overdue_grace_days", value)
    assert thresholds.load(book).overdue_grace_days == 1


def test_grace_is_by_where_the_date_came_from_and_days_late_count_from_the_date() -> None:
    grace = Grace(promised=1, shipment=2)
    day = date(2026, 11, 10)
    assert not expectation(day, None, day + timedelta(days=1), grace=grace).late
    assert expectation(day, None, day + timedelta(days=2), grace=grace).days_late == 2
    assert not expectation(None, day, day + timedelta(days=2), grace=grace).late
    assert expectation(None, day, day + timedelta(days=3), grace=grace).days_late == 3
    assert not expectation(day, None, day + timedelta(days=30), closed=True, grace=grace).late


# ---- when the engine runs


def test_entries_through_the_pages_bring_the_alerts_up_to_date_at_once(client: TestClient, env, po) -> None:  # noqa: ANN001
    with Session(env[1]) as check:  # the fixture PO was sent on 2026-11-04 and placed through the page
        assert live(check) == {("no_ack", None): "open"}
    assert (
        post(client, f"/orders/{po[0]}/ack", ack(po, [("6", "", "2026-11-10"), ("", "", "2026-11-10")])).status_code
        == 303
    )
    with Session(env[1]) as check:
        found = live(check)
    assert ("no_ack", None) not in found
    assert {("overdue", po[1]), ("overdue", po[2]), ("unconfirmed_balance", po[1])} <= set(found)


def test_accepting_a_document_brings_the_alerts_up_to_date_at_once(env, db, store, world, client: TestClient) -> None:  # noqa: ANN001
    late = line(1, "BLT-M8x40", 100, "14.90") | {"promised_date": "2026-11-02"}
    (row,) = read(env, db, store, good(lines=[late]))
    assert accept(client, row).status_code == 303
    db.expire_all()
    first_line = db.scalars(select(POLine.id).where(POLine.po_id == world["first"].id, POLine.line_no == 1)).one()
    assert live(db, "overdue") == {("overdue", first_line): "open"}


def test_a_failed_refresh_never_refuses_the_persons_change(
    book: Session, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def broken(*_: Any, **__: Any) -> alerts.Outcome:
        raise RuntimeError("database is locked")

    monkeypatch.setattr(alerts, "refresh", broken)
    with caplog.at_level(logging.WARNING, logger="po_dashboard.rules"):
        assert alerts.refresh_quietly(book) is None
    assert "alert refresh failed: RuntimeError" in caplog.text and "locked" not in caplog.text
    order(book)  # the session is still usable
    book.commit()


def test_the_hourly_clock_runs_at_start_and_tries_again_soon_after_a_failure(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[object] = []

    def fake(engine: object, today: date | None = None) -> alerts.Outcome:
        calls.append(engine)
        if len(calls) == 1:
            raise RuntimeError("busy")
        return alerts.Outcome(raised=1, open=1)

    monkeypatch.setattr(loop.alerts, "refresh_in", fake)

    async def go() -> None:
        task = asyncio.create_task(loop.run_rules("engine", interval=0.01, retry=0.01))  # type: ignore[arg-type]
        while len(calls) < 3:
            await asyncio.sleep(0.005)
        task.cancel()

    with caplog.at_level(logging.INFO, logger="po_dashboard.scanner"):
        asyncio.run(asyncio.wait_for(go(), 5))
    assert "alert rules failed: RuntimeError" in caplog.text and "alerts: 1 raised" in caplog.text


def test_the_engine_reads_and_writes_nothing_but_the_ledger_and_its_own_table() -> None:
    source = Path(alerts.__file__).read_text(encoding="utf-8")
    for forbidden in ("po_dashboard.models", "po_dashboard.mail", "audit(", "import requests", "httpx", "socket"):
        assert forbidden not in source, forbidden
