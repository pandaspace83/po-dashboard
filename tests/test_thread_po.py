# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
"""DEC-86: a document that prints no PO number takes it from the email it came in, when that email names exactly one
PO of the document's vendor after a PO label. Never without a known vendor, never another vendor's PO, never a PO the
document's own number contradicts."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from po_dashboard.db.ledger import VendorDomain
from po_dashboard.extraction import matcher
from test_gate import env  # noqa: F401
from test_intake import db  # noqa: F401
from test_matching import OWN, TODAY, answer, flags, line, message, world  # noqa: F401
from test_review import read, store  # noqa: F401

PARTIAL = [line(None, "BLT-M8x40", 40)]  # 40 of 100: not enough to find the PO by its lines alone


def decide(db: Session, reply: dict[str, Any], subject: str, body: str = "", sender: str = "Dana <dana@acme.test>"):  # noqa: ANN201
    msg, doc = message(db, sender=sender)
    msg.subject = subject
    db.flush()
    return matcher.decide(db, reply, "", msg, doc, own_domain=OWN, today=TODAY, thread_text=body)


def test_the_subject_names_the_po_of_a_document_that_prints_none(db: Session, world: dict[str, Any]) -> None:
    found = decide(db, answer(lines=PARTIAL), "Confirmation for your Purchase Order#: 4569586")
    assert (found.review_state, found.po_id) == ("waiting", world["first"].id)
    assert matcher.FROM_THREAD in flags(found) and "sender_not_vendor" not in flags(found)
    assert [f.level for f in found.flags if f.flag == matcher.FROM_THREAD] == ["note"]


def test_the_quoted_earlier_message_in_the_body_counts_too(db: Session, world: dict[str, Any]) -> None:
    body = "Please see attached.\n\n-----Original Message-----\nSubject: P.O. #4569586 from Contoso\n"
    found = decide(db, answer(lines=PARTIAL), "Order confirmation", body)
    assert found.po_id == world["first"].id and matcher.FROM_THREAD in flags(found)


def test_two_pos_of_the_vendor_in_the_thread_leave_it_for_a_person(db: Session, world: dict[str, Any]) -> None:
    found = decide(db, answer(lines=PARTIAL), "Two Purchase Orders", "PO 4569586 and PO 4570001 attached")
    assert (found.review_state, found.po_id) == ("unmatched", None) and matcher.FROM_THREAD not in flags(found)


def test_another_vendors_po_or_an_unknown_sender_never_matches(db: Session, world: dict[str, Any]) -> None:
    theirs = decide(db, answer(lines=PARTIAL), "Re: Purchase Order 4571000")  # Northwind's PO, Acme's sender
    assert theirs.po_id is None
    stranger = decide(db, answer(lines=PARTIAL), "Purchase Order 4569586", sender="x@unknown.test")
    assert stranger.po_id is None and matcher.FROM_THREAD not in flags(stranger)  # DEF-025: no vendor, no guess


def test_a_number_needs_a_po_label_and_must_stand_alone(db: Session, world: dict[str, Any]) -> None:
    for subject in ("Our ref 4569586", "Purchase Order 45695861", "PO 4569586X", "Quote 4569586"):
        assert decide(db, answer(lines=PARTIAL), subject).po_id is None, subject
    for subject in ("PO 4569586", "po#4569586", "Order No. 4569586", "purchase order number: 4569586"):
        assert decide(db, answer(lines=PARTIAL), subject).po_id == world["first"].id, subject


def test_the_documents_own_po_number_always_wins(db: Session, world: dict[str, Any]) -> None:
    own = decide(db, answer(po_number="4570001", lines=[line(1, "NUT-M8", 40)]), "Re: Purchase Order 4569586")
    assert own.po_id == world["second"].id and matcher.FROM_THREAD not in flags(own)
    unknown = decide(db, answer(po_number="9999999", lines=PARTIAL), "Re: Purchase Order 4569586")
    assert unknown.po_id is None  # it names a PO the app does not have: a person looks, nothing is guessed


def test_a_document_read_from_the_mailbox_takes_the_po_from_its_email(env, db, store, world) -> None:  # noqa: ANN001
    db.add(VendorDomain(vendor_id=world["acme"].id, domain="vendor.test"))  # the test mail comes from v@vendor.test
    db.commit()
    reply = answer(vendor_order_number="SO-7", lines=PARTIAL)
    body = "Your order SO-7 is confirmed. BLT-M8x40 40\n\n> Sent: Monday\n> Subject: Purchase Order 4569586"
    (row,) = read(env, db, store, reply, body=body, subject="Order confirmation")  # the PO only in the quoted mail
    assert (row.review_state, row.po_id) == ("waiting", world["first"].id)
    assert matcher.FROM_THREAD in {f["flag"] for f in json.loads(row.flags or "[]")}


def test_a_vendors_own_sales_order_number_that_equals_one_of_our_pos_is_not_taken_as_that_po(
    db: Session, world: dict[str, Any]
) -> None:
    """PD-10.2: only a PO label counts. The vendor's 'Sales Order 4570001' is its own number, even when the same
    digits are another PO of ours (DEF-040)."""
    for subject in ("Sales Order 4570001 confirmed", "Your sales order no. 4570001", "Vendor Order # 4570001"):
        assert decide(db, answer(lines=PARTIAL), subject).po_id is None, subject
    assert decide(db, answer(lines=PARTIAL), "Order 4570001 confirmed").po_id == world["second"].id


def test_a_new_pos_subject_with_an_older_quoted_po_in_the_thread_leaves_it_for_a_person(
    db: Session, world: dict[str, Any]
) -> None:
    """Quoted old orders: the subject names one PO, the quoted text another of the same vendor. Not guessed."""
    body = "> On Mon, Dana wrote:\n> Re: Purchase Order 4570001 (shipped last month)\n"
    found = decide(db, answer(lines=PARTIAL), "Purchase Order 4569586 confirmation", body)
    assert (found.review_state, found.po_id) == ("unmatched", None) and matcher.FROM_THREAD not in flags(found)


def test_two_documents_of_one_email_each_keep_the_po_they_print(db: Session, world: dict[str, Any]) -> None:
    """Attachments for different POs in one email: a printed PO number always wins over the email's subject."""
    subject = "Purchase Order 4569586 and 4570001: paperwork"
    one = decide(db, answer(po_number="4569586", lines=[line(1, "BLT-M8x40", 40)]), subject)
    two = decide(db, answer(po_number="4570001", lines=[line(1, "NUT-M8", 40)]), subject)
    assert (one.po_id, two.po_id) == (world["first"].id, world["second"].id)
    assert matcher.FROM_THREAD not in flags(one) and matcher.FROM_THREAD not in flags(two)
