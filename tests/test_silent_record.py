# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
"""The silent record (DEC-115 (6)): what the app would have accepted by itself against what a person did."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.db.ledger import Invoice
from po_dashboard.db.mail import Extraction
from po_dashboard.extraction import silent_record
from test_accept import accept
from test_again import arrive, bill, known_sender, press
from test_gate import env, post  # noqa: F401
from test_intake import db  # noqa: F401
from test_matching import line, world  # noqa: F401
from test_orders_web import client  # noqa: F401
from test_review import store  # noqa: F401


def test_each_document_is_counted_once_by_what_a_person_did(env, db: Session, store, world, client: TestClient) -> None:  # noqa: ANN001
    assert silent_record.kinds(db) == [] and "would have accepted" not in client.get("/system").text
    known_sender(db, world)

    def invoice(number: str) -> Extraction:
        reply, text = bill(number, 10 + int(number[-1]))  # the same quantity twice would be flagged as a copy
        return arrive(env, db, store, reply, text, number)

    assert accept(client, invoice("INV-1")).status_code == 303  # as read
    assert accept(client, invoice("INV-2"), line_0_qty="4").status_code == 303  # corrected
    press(client, invoice("INV-3"))  # nobody opened it
    refused = invoice("INV-4")
    no = {"version": str(refused.version), "reason": "no"}
    assert post(client, f"/review/{refused.id}/reject", no).status_code == 303
    taken_back = invoice("INV-5")
    assert accept(client, taken_back).status_code == 303
    db.expire_all()
    entry = db.scalars(select(Invoice).where(Invoice.invoice_number == "INV-5")).one()
    gone = post(client, f"/orders/{entry.po_id}/entries/invoice/{entry.id}/remove", {"reason": "wrong"})
    assert gone.status_code == 303
    invoice("INV-6")
    dear, text = bill("INV-7", 5)
    dear["lines"] = [line(1, "BLT-M8x40", 5, "19.90")]
    arrive(env, db, store, dear, text.replace("14.90", "19.90"), "INV-7")
    db.expire_all()
    (kind,) = silent_record.kinds(db)
    got = (kind.clean, kind.agreed, kind.corrected, kind.refused, kind.in_bulk, kind.waiting, kind.flagged)
    assert (kind.title, got) == ("Invoices", (6, 1, 2, 1, 1, 1, 1))
    page = client.get("/system").text
    assert "would have accepted by itself" in page and "of 4 a person opened" in page
