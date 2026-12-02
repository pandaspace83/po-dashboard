"""PD-9.10: the assistant's live adapter (ARCHITECTURE §17.4, DEC-77 (3)). It reads the app's own database through an
engine whose every connection refuses to write, says what the pages say, and links each accepted record to its email.
All records are made up (DEC-13). Today is Monday 11/16/2026."""

from __future__ import annotations

import ast
import socket
from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from ledger_world import Ledger
from po_dashboard.assistant.backend import PerformanceRow, RecordsBackend
from po_dashboard.assistant.contracts import AnswerKind, Role, SourceKind
from po_dashboard.assistant.graph import Assistant
from po_dashboard.assistant.live import LiveBackend, read_only_engine
from po_dashboard.config import Settings
from po_dashboard.customers import service
from po_dashboard.customers.intake import LineData, PoData, file_po
from po_dashboard.db.alerts import URGENCY, Alert
from po_dashboard.db.customers import SalesImport
from po_dashboard.db.ledger import Vendor
from po_dashboard.db.migrate import upgrade
from po_dashboard.ledger import performance, reports
from po_dashboard.models import llm
from po_dashboard.quickbooks.reconciliation import store
from po_dashboard.rules import alerts
from test_performance import TODAY, acme_world

ROOT = Path(__file__).resolve().parents[1]
D = Decimal


def build(db: Session) -> Ledger:
    w = acme_world(db)  # Acme Fasteners' five POs and Bolt Co, with PO-2 acknowledged from an email
    alerts.refresh(db, today=TODAY, now=datetime(2026, 11, 16, 12, tzinfo=UTC))
    northwind = service.create_customer(db, name="Northwind  Racing", contact_email="buyer@northwind.example.com")
    order = file_po(db, PoData("CP-1001", "USD", (LineData("Bolts:M8", D("10"), D("2.50")),), customer_id=northwind.id,
                               po_date=date(2026, 9, 1)))  # fmt: skip
    assert order.po is not None
    for n, (made, start, end) in enumerate(
        [("2026-09-02", "2026-08-01", "2026-08-31"), ("2026-11-03", "2026-09-15", "2026-10-31")], start=1
    ):
        db.add(SalesImport(file_name=f"sales_{n}.csv", file_hash=f"{n:064d}", stored_path=f"imports/{n}.csv",
                           mapping="{}", period_from=date.fromisoformat(start), period_to=date.fromisoformat(end),
                           created_at=datetime.fromisoformat(made + "T12:00:00+00:00")))  # fmt: skip
    store.run(db, cause="po_change", today=TODAY)
    return w


@pytest.fixture
def world(tmp_path: Path) -> Iterator[tuple[Engine, LiveBackend]]:
    engine = upgrade(Settings(data_dir=tmp_path / "data"))
    with Session(engine) as db:
        build(db)
        db.commit()
    backend = LiveBackend(engine, today=lambda: TODAY)
    yield engine, backend
    backend.close()
    engine.dispose()


# ---- read-only by construction


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO vendor (name, created_at, version) VALUES ('Planted', '2026-11-16', 1)",
        "UPDATE vendor SET name = 'Changed'",
        "DELETE FROM alert",
        "CREATE TABLE planted (x)",
        "DROP TABLE alert",
    ],
)
def test_a_write_through_the_live_adapter_fails_in_sqlite_itself(world: Any, statement: str) -> None:
    engine, backend = world
    with backend.engine.connect() as conn, pytest.raises(OperationalError, match="readonly"):
        conn.execute(text(statement))
    with Session(engine) as db:
        assert db.scalar(select(Vendor.name).where(Vendor.id == 1)) == "Acme Fasteners"


def test_an_orm_write_fails_too_and_the_apps_own_engine_still_writes(world: Any) -> None:
    engine, backend = world
    backend.po_status("PO-1")  # every pooled connection the adapter used refuses writes...
    with Session(backend.engine) as db, pytest.raises(OperationalError, match="readonly"):
        db.add(Vendor(name="Planted"))
        db.flush()
    with Session(engine) as db:  # ...and the app's own engine is untouched
        db.add(Vendor(name="Real new vendor"))
        db.commit()
    assert "Real new vendor" in backend.names().vendors


def test_only_a_database_file_is_read(tmp_path: Path) -> None:
    from sqlalchemy import create_engine

    with pytest.raises(ValueError, match="SQLite database file"):
        read_only_engine(create_engine("sqlite://"))


def test_the_live_adapter_takes_only_current_from_the_reconciliation_store() -> None:
    tree = ast.parse((ROOT / "src" / "po_dashboard" / "assistant" / "live.py").read_text(encoding="utf-8"))
    taken = [
        (node.module, [a.name for a in node.names])
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module and "reconciliation" in node.module
    ]
    store_imports = [names for module, names in taken if module.endswith(".store")]
    assert store_imports == [["current"]], taken  # never `run`, which writes
    assert all(not n.endswith(".store") for module, names in taken for n in names if module.endswith("reconciliation"))


# ---- the same rows the pages show


def test_it_is_a_records_backend_and_says_what_the_pages_say(world: Any) -> None:
    engine, backend = world
    assert isinstance(backend, RecordsBackend) and backend.as_of() == TODAY
    names = backend.names()
    assert names.vendors == ("Acme Fasteners", "Bolt Co") and names.customers == ("Northwind  Racing",)
    with Session(engine) as db:
        for show in ("all", "attention", "late", "no_ack", "slipped", "needs_update"):
            page = [(i.po_number, i.line_no, i.expectation.days_late, i.no_ack, i.slipped, i.needs_update)
                    for i in reports.open_items(db, TODAY, show)]  # fmt: skip
            said = [(r.po_number, r.line_no, r.days_late, r.no_ack, r.slipped, r.needs_update)
                    for r in backend.open_items(show)]  # fmt: skip
            assert said == page, show
        measured = performance.performance(db, TODAY)
        stored = sorted(
            (a for a in db.scalars(select(Alert)) if a.state != "cleared"), key=lambda a: (URGENCY[a.rule], a.id)
        )
    assert backend.vendor_performance() == [PerformanceRow.of(p) for p in measured]
    assert [(a.rule, a.po_number, a.line_no) for a in backend.alerts()] == [
        (a.rule, f"PO-{a.po_id}", None if a.po_line_id is None else _line_no(engine, a.po_line_id)) for a in stored
    ]
    assert {a.rule for a in backend.alerts()} >= {"overdue", "date_slip", "no_ack", "unconfirmed_balance"}


def _line_no(engine: Engine, line_id: int) -> int:
    from po_dashboard.db.ledger import POLine

    with Session(engine) as db:
        line = db.get(POLine, line_id)
        assert line is not None
        return line.line_no


def test_a_po_is_found_by_its_number_ignoring_case_with_its_lines_entries_and_email(world: Any) -> None:
    _, backend = world
    po = backend.po_status("po-2")
    assert po is not None and po.po_number == "PO-2" and po.vendor_contact == "orders@acme.example.com"
    assert po.vendor_contact_name == "Sam" and po.date_sent == date(2026, 11, 5)
    first, second = po.lines
    assert (first.status, first.confirmed, first.needs_update) == ("Shipped", D("6"), True)
    assert (second.days_late, second.promised_history) == (5, (date(2026, 11, 11),))
    ack, ship = po.entries
    assert (ack.kind, ack.accepted, ack.email_received) == ("acknowledgement", date(2026, 11, 10), date(2026, 11, 9))
    assert ack.email_id is not None and (ship.kind, ship.email_id) == ("shipment", None)
    assert backend.po_status("PO-404") is None and backend.po_status("PO 2") is None  # never a near match


def test_po_8100_is_found_when_asked_as_po_8100_but_never_a_near_number(world: Any) -> None:  # DEF-037
    from po_dashboard.db.ledger import POLine, PurchaseOrder

    engine, backend = world
    with Session(engine) as db:
        acme = db.scalar(select(PurchaseOrder).where(PurchaseOrder.po_number == "PO-2"))
        assert acme is not None
        plain = PurchaseOrder(po_number="8100", vendor_id=acme.vendor_id, currency="USD")
        db.add(plain)
        db.flush()
        db.add(POLine(po_id=plain.id, line_no=1, item="QRS-PLM-071", ordered_qty=D("2"), unit="EA",
                      unit_price=D("143.70")))  # fmt: skip
        db.commit()
    backend = LiveBackend(engine, today=lambda: TODAY)  # a fresh reader sees the new PO
    for asked in ("8100", "PO 8100", "po#8100", "P.O. 8100", "PO8100"):
        found = backend.po_status(asked)
        assert found is not None and found.po_number == "8100", asked
    for asked in ("PO 810", "PO 81000", "PO-8100"):  # a hyphen is part of a number: PO-8100 is not 8100
        assert backend.po_status(asked) is None, asked


def test_names_filters_and_the_customer_side(world: Any) -> None:
    _, backend = world
    assert len(backend.open_items(vendor="acme   FASTENERS")) == len(backend.open_items())
    assert backend.open_items(vendor="Acme") == [] and backend.alerts("Acme") == []
    assert backend.vendor_performance("Bolt Co")[0].judged_lines == 0 and backend.vendor_performance("Bolt") == []
    (order,) = backend.customer_orders(number="cp 1001")
    assert (order.number, order.customer, order.revision, order.total) == ("CP-1001", "Northwind  Racing", 0, D("25"))
    assert backend.customer_orders(customer="northwind racing") == [order]
    assert backend.customer_orders(customer="Northwind") == []
    found = backend.exceptions(customer_po="CP1001")
    assert found and all(e.customer_po == "CP-1001" for e in found)
    assert {e.level for e in backend.exceptions(level="preliminary")} <= {"preliminary"}
    uploads = backend.uploads()
    assert [u.file_name for u in uploads.uploads] == ["sales_2.csv", "sales_1.csv"]
    assert uploads.latest is not None and uploads.latest.uploaded == date(2026, 11, 3)


# ---- the assistant on live records


def test_the_assistant_answers_from_live_records_with_email_links_and_no_model_call(world: Any) -> None:
    _, backend = world

    def no_model(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("the rules decide these questions")

    bot = Assistant(backend, chat=no_model)
    got = bot.ask("What is the status of PO-2?")
    assert got.parts[0].kind is AnswerKind.ANSWER and "PO-2 to Acme Fasteners (sent 11/05/2026) is Open" in got.text
    assert "Acknowledgement accepted 11/10/2026, from the email received 11/09/2026" in got.text
    (email,) = [s for s in got.sources if s.kind is SourceKind.EMAIL]
    assert email.record_id is not None and email.label == "Email for PO-2 acknowledgement, received 11/09/2026"
    assert "Overdue, to do since 11/16/2026" in got.text  # the stored alert on line 2
    assert "On time: 40%" in bot.ask("How is Acme Fasteners doing?").text
    assert "No acknowledgement, to do since" in bot.ask("List the follow-ups").text
    draft = bot.ask("Draft a note to Acme Fasteners.", Role.BUYER)
    assert draft.parts[0].draft is not None and draft.parts[0].draft.to == "orders@acme.example.com"
    assert "Hello Sam," in draft.parts[0].draft.body  # the contact's name on the vendor record (PD-9.11)
    quantity = bot.ask("Draft a note about PO-2").parts[0]  # line 1 confirmed at 6 of 10: a quantity query too
    assert quantity.draft is not None
    assert "PO-2 line 1 also needs: quantity differs: ask them to confirm" in quantity.text


def test_a_live_run_makes_no_network_connection(world: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _, backend = world
    attempts: list[Any] = []

    def refuse(self: socket.socket, address: Any, *args: Any) -> None:
        attempts.append(address)
        raise OSError("no outside connection in this test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", lambda self, address: attempts.append(address) or 1)

    def down(*_a: Any, **_k: Any) -> Any:
        raise llm.ModelUnavailable("down")

    bot = Assistant(backend, chat=down)
    for question in ("Why is PO-1 flagged?", "Summarize the late lines", "How is Acme Fasteners doing?",
                     "Summarize the exceptions for Northwind Racing", "Draft a note about PO-2"):  # fmt: skip
        bot.ask(question)
    assert attempts == []
