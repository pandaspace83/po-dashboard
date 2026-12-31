# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
"""Looking again at documents already read (DEC-115 (4), (5)): Accept clean documents, and Unmatched documents matched
when their PO or vendor arrives. A stub model gives each answer; no model is called."""

from __future__ import annotations

import json
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from po_dashboard.db.ledger import Acknowledgement, Invoice, VendorDomain
from po_dashboard.db.mail import Extraction
from po_dashboard.db.models import AuditLog
from po_dashboard.extraction import matcher, queue
from po_dashboard.extraction.again import Rematcher
from po_dashboard.intake.reading import read_pending
from po_dashboard.intake.store import FileStore
from test_extraction_queue import Stub, extractor, rows
from test_gate import env, post  # noqa: F401
from test_intake import db, mail, put  # noqa: F401
from test_matching import answer, line, po, vendor, world  # noqa: F401
from test_orders_web import client  # noqa: F401
from test_review import store  # noqa: F401

ACK = "Acknowledgement for PO 4569586. Line 1 BLT-M8x40, 100 EA at $14.90, promised 2026-12-01."


def arrive(env, db: Session, store: FileStore, reply: dict[str, Any], body: str, subject: str) -> Extraction:  # noqa: ANN001
    """One email, read by the stub model: the way a document reaches Review."""
    before = {r.id for r in rows(db)}
    put(db, store, mail(subject=subject, body=body))
    read_pending(db, store, limit=500)
    queue.queue_missing(db, "stub:1b")
    db.commit()
    assert extractor(env, store, Stub(json.loads(json.dumps(reply, default=float)))).run_once().kind == "done"
    db.expire_all()
    (new,) = [r for r in rows(db) if r.id not in before]
    return new


def ack(**changes: Any) -> dict[str, Any]:
    one = line(1, "BLT-M8x40", 100, "14.90") | {"promised_date": "2026-12-01"}
    return answer(po_number="4569586", lines=[one]) | changes


def bill(number: str, qty: int) -> tuple[dict[str, Any], str]:
    reply = answer(doc_type="invoice", po_number="4569586", invoice_number=number,
                   lines=[line(1, "BLT-M8x40", qty, "14.90")])  # fmt: skip
    return reply, f"Invoice {number} for PO 4569586. Line 1 BLT-M8x40, {qty} EA at $14.90."


def known_sender(db: Session, world) -> None:  # noqa: ANN001
    db.add(VendorDomain(vendor_id=world["acme"].id, domain="vendor.test"))
    db.commit()


def press(client: TestClient, *shown: Extraction):  # noqa: ANN201
    return post(client, "/review/accept-clean", {"doc": [f"{r.id}:{r.version}" for r in shown]})


def test_one_press_accepts_the_clean_document_and_leaves_the_flagged_one(env, db, store, world, client) -> None:  # noqa: ANN001
    known_sender(db, world)
    clean = arrive(env, db, store, ack(), ACK, "Ack")
    dear = ack(lines=[line(1, "BLT-M8x40", 100, "19.90") | {"promised_date": "2026-12-02"}])
    flagged = arrive(env, db, store, dear, ACK.replace("14.90", "19.90").replace("12-01", "12-02"), "Ack 2")
    assert all(f["level"] == "note" for f in json.loads(clean.flags or "[]")), clean.flags  # a note is no check
    page = client.get("/review").text
    assert "Accept 1 clean document<" in page and f'value="{clean.id}:{clean.version}"' in page
    assert f'value="{flagged.id}:' not in page
    done = press(client, clean, flagged)  # even when a changed form names it, a flagged document is left alone
    assert done.status_code == 303 and done.headers["location"] == "/review?accepted=1&left=1"
    db.expire_all()
    assert [r.review_state for r in rows(db)] == ["accepted", "waiting"]
    kept = db.scalars(select(Acknowledgement)).one()
    assert kept.accepted_by is not None and kept.accepted_by == rows(db)[0].reviewed_by  # DEC-08: under a person's name
    assert db.scalars(select(AuditLog).where(AuditLog.action == "extraction.accept_clean")).one() is not None
    after = client.get(done.headers["location"]).text
    assert "Accepted 1 document." in after and "left for you to open" in after


def test_two_invoices_that_bill_too_much_together_are_not_both_accepted(env, db, store, world, client) -> None:  # noqa: ANN001
    """Each is within the order alone, so both are clean when read; the second is checked again after the first."""
    known_sender(db, world)
    first = arrive(env, db, store, *bill("INV-1", 60), "Invoice 1")
    second = arrive(env, db, store, *bill("INV-2", 70), "Invoice 2")
    press(client, first, second)
    db.expire_all()
    assert [r.review_state for r in rows(db)] == ["accepted", "waiting"]
    assert db.scalars(select(Invoice.invoice_number)).all() == ["INV-1"]


def test_an_old_page_accepts_nothing_and_a_second_press_records_nothing_twice(env, db, store, world, client) -> None:  # noqa: ANN001
    known_sender(db, world)
    row = arrive(env, db, store, ack(), ACK, "Ack")
    stale = post(client, "/review/accept-clean", {"doc": [f"{row.id}:{row.version + 5}", "x:1", "9999:1", ""]})
    assert stale.headers["location"] == "/review?accepted=0&left=1"
    press(client, row)
    press(client, row)
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(Acknowledgement)) == 1


def test_an_unknown_sender_is_never_clean(env, db, store, world, client) -> None:  # noqa: ANN001
    row = arrive(env, db, store, ack(), ACK, "Ack")
    assert "clean document" not in client.get("/review").text
    press(client, row)
    db.expire_all()
    assert rows(db)[0].review_state == "waiting"


def test_an_unmatched_document_finds_its_po_when_the_po_arrives(env, db, store, world, client) -> None:  # noqa: ANN001
    known_sender(db, world)
    again = Rematcher(env[1], store)
    late = arrive(env, db, store, ack(po_number="7001"), ACK.replace("4569586", "7001"), "Ack")
    assert late.review_state == matcher.UNMATCHED
    assert again.run_if_changed() == 0
    order = po(db, "7001", world["acme"], (1, "BLT-M8x40", "100", "14.90"))
    db.commit()
    assert again.run_if_changed() == 1
    db.expire_all()
    (found,) = rows(db)
    assert (found.review_state, found.po_id, json.loads(found.flags or "[]")) == ("waiting", order.id, [])
    assert db.scalar(select(func.count()).select_from(Acknowledgement)) == 0  # matched, never accepted
    assert db.scalars(select(AuditLog).where(AuditLog.action == "extraction.rematch")).one().user_id is None
    assert again.run_if_changed() == 0


def test_a_document_a_person_filed_is_not_brought_back(env, db, store, world, client) -> None:  # noqa: ANN001
    row = arrive(env, db, store, ack(po_number="7001"), ACK.replace("4569586", "7001"), "Ack")
    assert post(client, f"/review/{row.id}/file", {"version": str(row.version)}).status_code == 303
    po(db, "7001", world["acme"], (1, "BLT-M8x40", "100", "14.90"))
    db.commit()
    assert Rematcher(env[1], store).run_if_changed() == 0
    db.expire_all()
    assert rows(db)[0].review_state == matcher.NO_FACTS


def test_one_document_that_breaks_does_not_hold_back_the_others(env, db, store, world, client, monkeypatch) -> None:  # noqa: ANN001
    known_sender(db, world)
    ids = []
    for number in ("INV-1", "INV-2"):
        reply, text = bill(number, 10)
        reply["po_number"] = "9990001"
        ids.append(arrive(env, db, store, reply, text.replace("4569586", "9990001"), number).id)
    real, tried = Rematcher._one, []

    def one(self: Rematcher, ident: int) -> bool:
        tried.append(ident)
        if ident == ids[0]:
            raise ValueError("made up")
        return real(self, ident)

    monkeypatch.setattr(Rematcher, "_one", one)
    po(db, "9990001", world["acme"], (1, "BLT-M8x40", "50", "14.90"))
    db.commit()
    look = Rematcher(env[1], store)
    assert look.run_if_changed() == 1 and tried == ids
    assert look.run_if_changed() == 0 and tried == ids  # and the broken one is not tried without end


def test_the_clock_keeps_going_after_a_failed_look() -> None:
    import asyncio

    from po_dashboard.scheduler.loop import run_rematch

    class Breaks:
        looks = 0

        def run_if_changed(self) -> int:
            self.looks += 1
            raise RuntimeError("made up")

    async def run() -> int:
        one = Breaks()
        task = asyncio.create_task(run_rematch(one, interval=0.01))  # type: ignore[arg-type]
        while one.looks < 3:
            await asyncio.sleep(0.01)
        task.cancel()
        return one.looks

    assert asyncio.run(asyncio.wait_for(run(), 20)) >= 3
