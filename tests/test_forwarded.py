"""A forwarded vendor document is matched by who really wrote it (DEC-82): read from the forward's From: lines, only
when a company domain forwarded it, never alone enough to match a PO, and a person still accepts."""

# ruff: noqa: F811 (fixtures are imported by name, as in the other test files)
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from sqlalchemy.orm import Session

from po_dashboard.customers import config
from po_dashboard.db.customers import Setting
from po_dashboard.db.mail import Mailbox
from po_dashboard.extraction import forwarded, matcher
from test_extraction_queue import extractor, rows  # noqa: F401
from test_gate import env  # noqa: F401
from test_intake import db, mail, put, store  # noqa: F401
from test_matching import OWN, TODAY, World, answer, flags, line, message, vendor, world  # noqa: F401

COMPANY = frozenset({OWN})
FORWARDER = f"Dana <dana@{OWN}>"


def decide(db: Session, reply: dict[str, Any], *, sender: str, addresses: Iterable[str],
           domains: frozenset[str] = COMPANY) -> matcher.Decision:  # fmt: skip
    msg, doc = message(db, sender=sender)
    return matcher.decide(db, reply, "", msg, doc, own_domain=OWN, today=TODAY, forwarded=addresses,
                          company_domains=domains)  # fmt: skip


# ---- reading the From: lines

GMAIL = """Hi, see below.

---------- Forwarded message ---------
From: Acme Sales <orders@acme.test>
Date: Mon, Nov 9, 2026
Subject: Confirmation for PO 4569586
To: Purchasing <purchasing@example-buyer.test>
"""
OUTLOOK = """FYI

From: Acme Sales <orders@acme.test>
Sent: Monday, November 9, 2026 9:12 AM
To: Dana
Subject: FW: PO 4569586
"""


def test_the_from_lines_of_a_gmail_and_an_outlook_forward_are_read() -> None:
    assert forwarded.from_addresses(GMAIL) == ["orders@acme.test"]
    assert forwarded.from_addresses(OUTLOOK) == ["orders@acme.test"]


def test_a_double_forward_and_a_quoted_forward_give_every_address_once() -> None:
    text = "From: dana@example-buyer.test\n> From: Sam <sam@acme.test>\nFrom: SAM <Sam@acme.test>\nSent: x\n"
    assert forwarded.from_addresses(text) == ["dana@example-buyer.test", "sam@acme.test"]


def test_a_message_with_no_forward_gives_nothing() -> None:
    assert forwarded.from_addresses("Please see attached.\nThanks, Dana") == []


# ---- who may forward (DEC-82 (1))


def test_a_blank_setting_trusts_the_mailboxs_own_domain_but_never_a_public_provider(db: Session, world: World) -> None:
    assert forwarded.company_domains(db, "purchasing@example-buyer.test") == COMPANY
    assert forwarded.company_domains(db, "po.mailbox@gmail.com") == frozenset()


def test_the_setting_names_the_trusted_domains(db: Session, world: World) -> None:
    db.merge(Setting(key=forwarded.SETTING, value="racecorp.example, example.test"))
    db.commit()
    assert forwarded.company_domains(db, "po.mailbox@gmail.com") == {"racecorp.example", "example.test"}
    assert config.names(db, forwarded.SETTING) == {"racecorp.example", "example.test"}


# ---- using them


def test_a_forward_by_the_company_names_the_vendor_and_needs_no_sender_tick(db: Session, world: World) -> None:
    found = decide(db, answer(po_number="4569586"), sender=FORWARDER, addresses=["orders@acme.test"])
    assert (found.review_state, found.po_id, found.vendor_id) == ("waiting", world["first"].id, world["acme"].id)
    assert "sender_not_vendor" not in flags(found) and matcher.FORWARDED in flags(found)


def test_a_forward_from_another_vendor_than_the_pos_still_needs_the_tick(db: Session, world: World) -> None:
    found = decide(db, answer(po_number="4569586"), sender=FORWARDER, addresses=["x@northwind.test"])
    assert found.po_id == world["first"].id
    assert {"sender_not_vendor", matcher.FORWARDED} <= flags(found)


def test_a_from_line_in_a_message_from_outside_is_just_text(db: Session, world: World) -> None:
    found = decide(db, answer(po_number="4569586"), sender="Eve <eve@elsewhere.test>", addresses=["orders@acme.test"])
    assert matcher.FORWARDED not in flags(found) and "sender_not_vendor" in flags(found)


def test_a_forward_names_a_vendor_by_contact_address_too(db: Session, world: World) -> None:
    world["acme"].contact_email = "Sales.Desk@elsewhere.test"
    db.commit()
    found = decide(db, answer(po_number="9999999"), sender=FORWARDER, addresses=["sales.desk@elsewhere.test"])
    assert (found.review_state, found.po_id, found.vendor_id) == ("unmatched", None, world["acme"].id)


def test_an_unknown_vendor_or_two_vendors_leave_things_as_they_were(db: Session, world: World) -> None:
    for addresses in (["x@nobody.test"], ["orders@acme.test", "x@northwind.test"], [f"dana@{OWN}"]):
        found = decide(db, answer(po_number="4569586"), sender=FORWARDER, addresses=addresses)
        assert found.po_id == world["first"].id and "sender_not_vendor" in flags(found), addresses
        assert matcher.FORWARDED not in flags(found), addresses


def test_the_forward_alone_never_matches_a_po(db: Session, world: World) -> None:
    found = decide(db, answer(), sender=FORWARDER, addresses=["orders@acme.test"])
    assert found.po_id is None
    found = decide(db, answer(po_number="9999999", lines=[line(1, "ZZZ", 1)]), sender=FORWARDER,
                   addresses=["orders@acme.test"])  # fmt: skip
    assert found.po_id is None and found.review_state == "unmatched"


def test_the_stored_body_is_read_for_its_addresses(db: Session, store: Any, world: World) -> None:
    msg, doc = message(db, sender=FORWARDER)
    doc.text_path = store.put(GMAIL.encode())[1]
    db.commit()
    assert forwarded.body_addresses(db, store, msg) == ["orders@acme.test"]
    box = db.get(Mailbox, msg.mailbox_id)
    assert box is not None and forwarded.company_domains(db, box.address) == COMPANY
