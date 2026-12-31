# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
"""A vendor's own part numbers, learned from a person's correction (DEC-94, DEC-115 (3)): suggested once, used only
after a Yes, only for that vendor, and removable. A stub model gives each answer; no model is called."""

from __future__ import annotations

import json
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.db.ledger import POLine, VendorPart
from po_dashboard.db.mail import Extraction, SourceDocument
from po_dashboard.db.models import AuditLog
from po_dashboard.extraction import matcher
from po_dashboard.extraction.again import Rematcher, looks_clean
from po_dashboard.extraction.matching import PoLine, item_elsewhere, match_lines
from po_dashboard.intake.store import FileStore
from test_accept import accept
from test_again import arrive, bill, known_sender
from test_gate import env, post  # noqa: F401
from test_intake import db  # noqa: F401
from test_matching import line, po, vendor, world  # noqa: F401
from test_orders_web import client  # noqa: F401
from test_review import store  # noqa: F401

THEIRS = "ZX-880-B"


def their_bill(env, db: Session, store: FileStore, number: str, qty: int, item: str = THEIRS) -> Extraction:  # noqa: ANN001
    """An invoice that prints the vendor's own part number and no PO line number."""
    reply, text = bill(number, qty)
    reply["lines"] = [line(None, item, qty, "14.90")]
    return arrive(env, db, store, reply, text.replace("Line 1 BLT-M8x40", item), number)


def flags(row: Extraction) -> set[str]:
    return {f["flag"] for f in json.loads(row.flags or "[]")}


def parts(db: Session) -> list[VendorPart]:
    db.expire_all()
    return list(db.scalars(select(VendorPart).order_by(VendorPart.id)))


def say(client: TestClient, part: VendorPart, answer: str, **more: str):  # noqa: ANN201
    return post(client, f"/vendors/{part.vendor_id}/parts/{part.id}/{answer}", more)


def test_a_correction_is_suggested_once_and_used_only_after_a_yes(env, db, store, world, client: TestClient) -> None:  # noqa: ANN001
    known_sender(db, world)
    first = their_bill(env, db, store, "INV-1", 10)
    waits = their_bill(env, db, store, "INV-2", 20)
    assert "line_unassigned" in flags(first) and accept(client, first).status_code == 400
    assert parts(db) == []  # a refused Accept suggests nothing
    assert accept(client, first, line_0_line_no="1").status_code == 303
    (part,) = parts(db)
    assert (part.vendor_id, part.their_item, part.our_item, part.state) == (
        world["acme"].id, THEIRS, "BLT-M8x40", "proposed")  # fmt: skip
    # suggested is not approved: nothing changes yet
    assert Rematcher(env[1], store).run_if_changed() == 0
    db.expire_all()
    assert "line_unassigned" in flags(waits)
    message = db.scalars(select(SourceDocument.message_id).where(SourceDocument.id == first.document_id)).one()
    for page in ("/review", f"/review/message/{message}", f"/vendors/{part.vendor_id}"):
        assert "Yes, remember" in client.get(page).text, page
    done = say(client, part, "approve", back=f"message:{message}")
    assert done.headers["location"] == f"/review/message/{message}"
    (part,) = parts(db)
    assert part.state == "approved" and part.decided_by is not None and part.decided_at is not None
    # the one already waiting is checked again by itself, and is now clean
    assert Rematcher(env[1], store).run_if_changed() == 1
    db.expire_all()
    assert "line_unassigned" not in flags(waits) and "vendor_part" in flags(waits) and looks_clean(waits)
    # and the next one needs nobody to type anything; the question is not asked again
    third = their_bill(env, db, store, "INV-3", 30)
    assert "vendor_part" in flags(third) and looks_clean(third) and accept(client, third).status_code == 303
    assert len(parts(db)) == 1 and "Yes, remember" not in client.get("/review").text


def test_no_is_remembered_and_the_question_is_not_asked_again(env, db, store, world, client: TestClient) -> None:  # noqa: ANN001
    known_sender(db, world)
    assert accept(client, their_bill(env, db, store, "INV-1", 10), line_0_line_no="1").status_code == 303
    (part,) = parts(db)
    assert say(client, part, "decline", back="review").headers["location"] == "/review"
    assert say(client, part, "approve").status_code == 400  # answered already
    second = their_bill(env, db, store, "INV-2", 20)
    assert "line_unassigned" in flags(second)
    assert accept(client, second, line_0_line_no="1").status_code == 303
    assert [p.state for p in parts(db)] == ["declined"] and "Yes, remember" not in client.get("/review").text


def test_forgetting_a_part_number_puts_the_question_back(env, db, store, world, client: TestClient) -> None:  # noqa: ANN001
    known_sender(db, world)
    assert accept(client, their_bill(env, db, store, "INV-1", 10), line_0_line_no="1").status_code == 303
    say(client, parts(db)[0], "approve")
    waits = their_bill(env, db, store, "INV-2", 20)
    look = Rematcher(env[1], store)
    look.run_if_changed()
    page = client.get(f"/vendors/{world['acme'].id}").text
    assert "Part numbers remembered" in page and f"Forget {THEIRS}" in page
    assert say(client, parts(db)[0], "remove").status_code == 303
    assert parts(db) == [] and look.run_if_changed() == 1
    db.expire_all()
    assert "line_unassigned" in flags(waits)
    names = set(db.scalars(select(AuditLog.action).where(AuditLog.action.like("vendor.part%"))))
    assert names == {"vendor.part_propose", "vendor.part_approve", "vendor.part_remove"}


def test_a_part_number_belongs_to_its_vendor_only(env, db, store, world, client: TestClient) -> None:  # noqa: ANN001
    known_sender(db, world)
    assert accept(client, their_bill(env, db, store, "INV-1", 10), line_0_line_no="1").status_code == 303
    (part,) = parts(db)
    say(client, part, "approve")
    other = vendor(db, "Other Supply", "other-supply.test")
    theirs = po(db, "7700001", other, (1, "BLT-M8x40", "5", "14.90"))
    db.commit()
    db.expire_all()
    assert all(not x.also for x in matcher.po_lines_for(db, theirs.id, "invoice"))
    mine = matcher.po_lines_for(db, first_po(db, world), "invoice")
    assert [x.also for x in mine if x.item == "BLT-M8x40"] == [frozenset({THEIRS})]
    assert all(not x.also for x in matcher.po_lines_for(db, first_po(db, world), "purchase_order"))  # our own numbers
    assert post(client, f"/vendors/{other.id}/parts/{part.id}/remove", {}).status_code == 400  # not that vendor's
    assert len(parts(db)) == 1


def first_po(db: Session, world) -> int:  # noqa: ANN001
    found = db.scalar(select(POLine.po_id).where(POLine.item == "BLT-M8x40").order_by(POLine.id))
    assert found is not None
    return found


def test_what_is_never_suggested(env, db, store, world, client: TestClient) -> None:  # noqa: ANN001
    known_sender(db, world)
    left_out = their_bill(env, db, store, "INV-1", 10)
    accept(client, left_out, line_0_skip="1", line_0_line_no="1")
    short = their_bill(env, db, store, "INV-2", 20, item="B2")  # too short to be a part number
    assert accept(client, short, line_0_line_no="1").status_code == 303
    placed = their_bill(env, db, store, "INV-3", 5, item="BLT-M8x40")  # nothing to learn: it was placed
    assert accept(client, placed).status_code == 303
    assert parts(db) == []


def test_our_own_number_comes_first_and_a_disagreement_goes_to_a_person() -> None:
    one = PoLine(1, "BOLT-1", Decimal(5), also=frozenset({"BOLT-2", "V-9"}))
    two = PoLine(2, "BOLT-2", Decimal(5))
    assert match_lines([{"item": "bolt-2"}, {"item": "V-9"}], [one, two]) == [2, 1]
    both = PoLine(3, "BOLT-3", Decimal(5), also=frozenset({"V-9"}))
    assert match_lines([{"item": "V-9"}], [one, both]) == [None]  # it stands for two of our items: a person decides
    assert match_lines([{"item": "V-9", "line_no": 2}], [one, two]) == [None]  # its number says another line
    assert item_elsewhere({"item": "V-9", "line_no": 2}, [one, two]) == 1


def test_the_page_to_return_to_is_never_an_address(env, db, store, world, client: TestClient) -> None:  # noqa: ANN001
    known_sender(db, world)
    assert accept(client, their_bill(env, db, store, "INV-1", 10), line_0_line_no="1").status_code == 303
    (part,) = parts(db)
    went = say(client, part, "decline", back="https://evil.test/").headers["location"]
    assert went == f"/vendors/{part.vendor_id}?saved=1"
