"""The one place that matches a stored document against the records: when it is first read, when it is looked at again,
and when a person attaches it to a PO or chooses its vendor. It gathers what the matcher needs from the stored message
(who forwarded what, whether it really came from inside the company) so the three can never drift apart."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from po_dashboard.db.mail import Mailbox, SourceDocument, SourceMessage
from po_dashboard.extraction import forwarded, matcher, window
from po_dashboard.extraction import party as parties
from po_dashboard.extraction.validate import NOTE, Flag
from po_dashboard.intake.sender import proven_internal
from po_dashboard.intake.store import FileStore


@dataclass(frozen=True)
class Origin:
    """Where a message came from, as code reads it. The addresses are evidence, not proof (DEC-101 (3))."""

    own_domain: str | None
    company: frozenset[str]  # every domain that is the company's
    body: str
    sent_to: tuple[str, ...]  # the outside addresses a PO went to: the message's own, else the forwarded To and Cc
    proven: bool | None  # Microsoft 365's own mark for mail from inside; None when the provider gives none
    sent_on: date | None


def origin(db: Session, store: FileStore, message: SourceMessage) -> Origin:
    mailbox = db.get(Mailbox, message.mailbox_id)
    own = matcher.own_domain_of(db, message)
    company = forwarded.company_domains(db, mailbox.address if mailbox else None) | ({own} if own else set())
    body = forwarded.body_text(db, store, message)
    inside = forwarded.below_headers(body)  # the message's own To and Date must not pass for the forward's
    direct = matcher.outside_addresses(message.recipients, company)
    sent_to = direct or tuple(a for a in forwarded.to_addresses(inside) if a.rsplit("@", 1)[1] not in company)
    try:
        proven = proven_internal(store.read(message.raw_path), mailbox.provider if mailbox else None)
    except (OSError, ValueError):
        proven = False
    arrived = message.received_at.astimezone().date()
    return Origin(
        own_domain=own, company=frozenset(company), body=body, sent_to=sent_to, proven=proven,
        sent_on=arrived if direct else forwarded.sent_on(inside, arrived),
    )  # fmt: skip


def match(
    db: Session, store: FileStore, message: SourceMessage, document: SourceDocument, answer: Mapping[str, Any],
    fitted: window.Windowed, *, today: date, own_id: int | None, party: parties.Party | None = None,
    force_po_id: int | None = None, force_vendor_id: int | None = None, again: bool = False,
) -> matcher.Decision:  # fmt: skip
    came = origin(db, store, message)
    found = matcher.decide(
        db, answer, fitted.text, message, document, own_domain=came.own_domain, today=today,
        read_in_part=fitted.read_in_part, own_id=own_id, force_po_id=force_po_id,
        forwarded=forwarded.from_addresses(came.body),
        company_domains=forwarded.company_domains(db, _address(db, message)),
        thread_text=came.body, again=again, party=party, sent_to=came.sent_to, proven=came.proven,
        force_vendor_id=force_vendor_id,
    )  # fmt: skip
    if _nothing_new(db, answer, found):
        return replace(found, review_state=matcher.NO_FACTS, flags=[Flag(matcher.PO_RECORDED, NOTE)])
    return found


def _address(db: Session, message: SourceMessage) -> str | None:
    mailbox = db.get(Mailbox, message.mailbox_id)
    return mailbox.address if mailbox else None


def _nothing_new(db: Session, answer: Mapping[str, Any], found: matcher.Decision) -> bool:
    """One of our POs that is already recorded, line for line the same: another copy asks nobody anything. It is filed
    where it can be found. Any difference, and any check beyond "it exists", still goes to a person."""
    from po_dashboard.extraction.review import po_differences

    if answer.get("doc_type") != "purchase_order" or found.review_state != matcher.WAITING or found.po_id is None:
        return False
    checks = {f.flag for f in found.flags if f.level != NOTE}
    lines = [x for x in answer.get("lines") or [] if isinstance(x, Mapping)]
    return checks == {"po_already_exists"} and bool(lines) and not po_differences(db, found.po_id, answer)
