"""Vendor performance (PD-9.9, OPEN-31, DEC-77 (2)): the five measures, tested like the status engine, and the
Performance section on the vendor's page.

November 2026: Monday the 2nd, the 9th and the 16th; the 7th and 8th, 14th and 15th are a weekend. Today is Monday
11/16/2026."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from ledger_world import Ledger
from po_dashboard.config import Settings
from po_dashboard.db.migrate import upgrade
from po_dashboard.ledger import performance
from test_gate import env, new_client, sign_in  # noqa: F401

TODAY = date(2026, 11, 16)


@pytest.fixture
def book(tmp_path: Path) -> Iterator[Session]:
    engine = upgrade(Settings(data_dir=tmp_path / "ledger"))
    with Session(engine) as session:
        yield session
    engine.dispose()


def acme_world(db: Session) -> Ledger:
    """Acme's four POs, worked out by hand in the comments; Bolt Co has none."""
    w = Ledger(db)
    acme = w.vendor("Acme Fasteners", "orders@acme.example.com", "Sam")
    w.vendor("Bolt Co")
    # PO-1, sent Monday 11/02, acknowledged Wednesday 11/04 (2 business days). Line 1 ships by its promise (on time);
    # line 2's promise moves from 11/10 to 11/20 (one slip) and it ships 11/13: early for the new date, but 3 days
    # late against the first promise.
    # Line 3 is cancelled and counts nowhere.
    po1, (a, b, c) = w.po("PO-1", acme, "2026-11-02", ("Bolt", "10", "2"), ("Nut", "10", "1"), ("Washer", "4", "1"))
    w.ack(po1, "2026-11-04", {a: ("2026-11-10", None), b: ("2026-11-10", None)})
    w.ack(po1, "2026-11-06", {b: ("2026-11-20", None)})
    w.ship(po1, "2026-11-09", {a: "10"})
    w.ship(po1, "2026-11-13", {b: "10"})
    w.close(c, "cancelled", "2026-11-05")
    # PO-2, sent Thursday 11/05, acknowledged from an email received Monday 11/09 (2 business days) though accepted on
    # 11/10. Line 1 is confirmed at 6 of 10 and ships 6 on its promise: on time, and short. Line 2 was promised 11/11
    # and has not shipped: late 5 days so far.
    po2, (d, e) = w.po("PO-2", acme, "2026-11-05", ("Bracket", "10", "3"), ("Clip", "5", "1"))
    w.ack(po2, "2026-11-10", {d: ("2026-11-12", "6"), e: ("2026-11-11", None)}, document=w.email("2026-11-09"))
    w.ship(po2, "2026-11-12", {d: "6"})
    # PO-3, sent 11/10 and not acknowledged: waiting. No promise, so no line is judged.
    w.po("PO-3", acme, "2026-11-10", ("Spring", "3", "1"))
    # PO-4, sent 11/02, acknowledged 11/03 (1 business day), promised 11/12, closed short by hand on 11/13: 1 day late.
    po4, (f,) = w.po("PO-4", acme, "2026-11-02", ("Pin", "8", "1"))
    w.ack(po4, "2026-11-03", {f: ("2026-11-12", None)})
    w.close(f, "short", "2026-11-13")
    # PO-5 was promised for tomorrow and has not shipped: not due, so not judged.
    po5, (g,) = w.po("PO-5", acme, None, ("Rivet", "5", "1"))
    w.ack(po5, "2026-11-12", {g: ("2026-11-17", None)})
    return w


def test_the_five_measures_for_a_vendor_worked_out_by_hand(book: Session) -> None:
    acme_world(book)
    acme, bolt = performance.performance(book, TODAY)
    assert (acme.vendor, bolt.vendor) == ("Acme Fasteners", "Bolt Co")
    # On time: PO-1 line 1 and PO-2 line 1 of five judged lines (PO-1 line 2, PO-2 line 2 and PO-4 are late).
    assert (acme.on_time_lines, acme.judged_lines, acme.on_time_percent) == (2, 5, 40)
    assert sorted(acme.late_days) == [1, 3, 5] and acme.average_days_late == Decimal("3.0")
    assert sorted(acme.ack_days) == [1, 2, 2] and acme.average_ack_days == Decimal("1.7") and acme.waiting_pos == 1
    assert (acme.promised_pos, sorted(acme.slips), acme.most_slips) == (4, [0, 0, 0, 1], 1)
    assert acme.slips_per_po == Decimal("0.3")  # 0.25, rounded half up
    assert (acme.short_lines, acme.finished_lines) == (2, 4)
    assert bolt.empty and bolt.on_time_percent is None and bolt.average_days_late is None


def test_meeting_a_slipped_date_is_not_on_time_and_the_measure_moves_with_today(book: Session) -> None:
    w = Ledger(book)
    acme = w.vendor("Acme Fasteners")
    po, (a,) = w.po("PO-9", acme, "2026-11-02", ("Bolt", "10", "2"))
    w.ack(po, "2026-11-03", {a: ("2026-11-10", None)})
    (p,) = performance.performance(book, date(2026, 11, 10))
    assert p.judged_lines == 0  # due today: not judged yet
    w.ack(po, "2026-11-09", {a: ("2026-11-20", None)})
    w.ship(po, "2026-11-19", {a: "10"})
    (p,) = performance.performance(book, date(2026, 11, 20))
    assert (p.on_time_lines, p.late_days, p.slips) == (0, (9,), (1,))


def test_an_invoice_finishes_a_line_on_its_date_and_an_earlier_move_is_not_a_slip(book: Session) -> None:
    w = Ledger(book)
    acme = w.vendor("Acme Fasteners")
    po, (a,) = w.po("PO-9", acme, "2026-11-02", ("Bolt", "10", "2"))
    w.ack(po, "2026-11-03", {a: ("2026-11-12", None)})
    w.ack(po, "2026-11-04", {a: ("2026-11-10", None)})  # earlier: good news, not a slip
    w.invoice(po, "INV-1", "2026-11-10", {a: ("10", "2")})  # no shipping notice; the invoice is the evidence
    (p,) = performance.performance(book, TODAY)
    assert (p.on_time_lines, p.judged_lines, p.slips, p.short_lines, p.finished_lines) == (1, 1, (0,), 0, 1)


def test_one_vendor_alone_and_the_words_say_when_there_is_nothing_to_count(book: Session) -> None:
    acme_world(book)
    (bolt,) = performance.performance(book, TODAY, vendor_id=2)
    assert bolt.vendor == "Bolt Co"
    assert all(value == "nothing to count yet" for _, value in performance.words(bolt))
    (acme,) = performance.performance(book, TODAY, vendor_id=1)
    said = dict(performance.words(acme))
    assert said["On time"] == "40% (2 of 5 lines finished by the first promised date)"
    assert said["Days late"] == "3.0 on average, over 3 late lines"
    assert said["To acknowledge"] == "1.7 business days on average, over 3 POs; 1 PO still waiting"
    assert said["Slips per PO"] == "0.3 on average over 4 POs with a promised date; at most 1 on one PO"
    assert said["Short shipments"] == "2 of 4 finished lines"


def test_the_vendor_page_shows_the_performance_section(env) -> None:  # noqa: ANN001
    app, engine, _ = env
    with Session(engine) as db:
        acme_world(db)
        db.commit()
    client = new_client(app)
    sign_in(client, "buyer@example.com")
    page = client.get("/vendors/1")
    assert page.status_code == 200 and "Performance" in page.text and "all time" in page.text
    assert "finished by the first promised date" in page.text and "business days on average" in page.text
    assert "nothing to count yet" in client.get("/vendors/2").text


# ---- the assistant reports the measures and never works them out (PD-9.9)


def test_the_assistant_row_gives_the_same_words_as_the_vendor_page(book: Session) -> None:
    from po_dashboard.assistant.backend import PerformanceRow

    acme_world(book)
    for measured in performance.performance(book, TODAY):
        assert PerformanceRow.of(measured).words == performance.words(measured)


@pytest.mark.parametrize(
    "bad",
    [
        {"judged_lines": 2, "on_time_lines": 3},
        {"judged_lines": 2, "on_time_lines": 1},  # one judged line is neither on time nor late
        {"judged_lines": 1, "late_days": [0]},
        {"ack_days": [-1]},
        {"finished_lines": 1, "short_lines": 2},
    ],
)
def test_a_fixture_cannot_hold_measures_the_code_would_never_produce(bad: dict) -> None:  # type: ignore[type-arg]
    from pydantic import ValidationError

    from po_dashboard.assistant.backend import PerformanceRow

    with pytest.raises(ValidationError):
        PerformanceRow(vendor="Acme", **bad)


def test_doing_counts_as_performance_only_when_a_vendor_is_named() -> None:
    from po_dashboard.assistant import workflows
    from po_dashboard.assistant.backend import SyntheticBackend
    from po_dashboard.assistant.contracts import Confidence, Identifiers, Intent, Part, Reason, Role, WorkflowRequest

    backend = SyntheticBackend.from_file()

    def read(words: str, **ids: tuple[str, ...]) -> str:
        part = Part(intent=Intent.ASK, words=words, identifiers=Identifiers(**ids), reasons=(Reason.MODEL,),
                    confidence=Confidence.MEDIUM)  # fmt: skip
        found = workflows.read(WorkflowRequest(intent=Intent.ASK, part=part, role=Role.BUYER), backend)
        return " ".join(f.text for f in found.evidence.findings)

    assert "over all time" not in read("What are the late lines doing?")
    assert "over all time" in read("How is Acme Fasteners doing?", vendors=("Acme Fasteners",))
    assert "over all time" not in read("How is PO-1005 doing?", po_numbers=("PO-1005",))
