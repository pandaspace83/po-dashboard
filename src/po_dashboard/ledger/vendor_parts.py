"""A vendor's own part numbers for our items (DEC-94, DEC-102 (5), DEC-115 (3)): "Acme's AX-T-4R-B is our AX-T-4R".

A rule is only ever suggested when a person, accepting a document, says which PO line a part number belongs to that the
app could not place. It changes nothing until a person approves it, once. From then on the vendor's number counts as
ours when that vendor's documents are matched to its POs (`extraction/matching.py`), with a note on the line. A person
can remove it on the vendor's page. One that was declined is kept, so the same question is not asked again. Every step
is audited. Nothing here commits."""

from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.auth.service import audit
from po_dashboard.db.base import utcnow
from po_dashboard.db.ledger import Vendor, VendorPart
from po_dashboard.db.models import AppUser
from po_dashboard.extraction.matching import item_key
from po_dashboard.ledger.errors import LedgerError

PROPOSED, APPROVED, DECLINED = "proposed", "approved", "declined"
SHORTEST, LONGEST = 3, 200  # a shorter "part number" is a line number or a unit


def approved_for(db: Session, vendor_id: int) -> dict[str, frozenset[str]]:
    """For each of our items, as compared, the vendor's approved numbers for it."""
    found: dict[str, set[str]] = {}
    for ours, theirs in db.execute(
        select(VendorPart.our_key, VendorPart.their_key).where(
            VendorPart.vendor_id == vendor_id, VendorPart.state == APPROVED
        )
    ):
        found.setdefault(ours, set()).add(theirs)
    return {ours: frozenset(theirs) for ours, theirs in found.items()}


def propose(
    db: Session, vendor_id: int, pairs: Iterable[tuple[str, str]], *, document_id: int, actor: AppUser,
    client_address: str | None = None,
) -> int:  # fmt: skip
    """Keep each (the vendor's number, our item) as a suggestion. One already suggested, approved or declined is left
    as it is. Returns how many are new."""
    new = 0
    for theirs, ours in dict.fromkeys(pairs):
        theirs, ours = " ".join(theirs.split()), " ".join(ours.split())
        their_key, our_key = item_key(theirs), item_key(ours)
        fits = SHORTEST <= len(their_key) and len(theirs) <= LONGEST and theirs.isprintable()
        if not fits or not our_key or len(ours) > LONGEST or their_key == our_key:
            continue
        if db.scalar(select(VendorPart.id).where(
            VendorPart.vendor_id == vendor_id, VendorPart.their_key == their_key, VendorPart.our_key == our_key
        )) is not None:  # fmt: skip
            continue
        part = VendorPart(vendor_id=vendor_id, their_item=theirs, their_key=their_key, our_item=ours, our_key=our_key,
                          state=PROPOSED, document_id=document_id)  # fmt: skip
        db.add(part)
        db.flush()
        audit(db, "vendor.part_propose", actor, f"vendor:{vendor_id}", client_address,
              after={"part": part.id, "from_document": document_id})  # fmt: skip
        new += 1
    return new


def _part(db: Session, vendor_id: int, part_id: int) -> VendorPart:
    part = db.get(VendorPart, part_id)
    if part is None or part.vendor_id != vendor_id:
        raise LedgerError("That part number is not on this vendor any more.")
    return part


def decide(
    db: Session, vendor_id: int, part_id: int, approve: bool, actor: AppUser, client_address: str | None = None
) -> None:
    """A person's Yes or No to a suggestion. A second press of the same answer changes nothing."""
    part = _part(db, vendor_id, part_id)
    wanted = APPROVED if approve else DECLINED
    if part.state == wanted:
        return
    if part.state != PROPOSED:
        raise LedgerError("Someone has already answered that one. Reload the page.")
    part.state, part.decided_by, part.decided_at = wanted, actor.id, utcnow()
    audit(db, "vendor.part_approve" if approve else "vendor.part_decline", actor, f"vendor:{vendor_id}",
          client_address, before={"part": part.id, "state": PROPOSED},
          after={"their_item": part.their_item, "our_item": part.our_item, "state": wanted})  # fmt: skip


def remove(db: Session, vendor_id: int, part_id: int, actor: AppUser, client_address: str | None = None) -> None:
    """Forget a rule. Documents already accepted keep what a person accepted; the question may be asked again."""
    part = _part(db, vendor_id, part_id)
    audit(db, "vendor.part_remove", actor, f"vendor:{vendor_id}", client_address,
          before={"their_item": part.their_item, "our_item": part.our_item, "state": part.state})  # fmt: skip
    db.delete(part)


def waiting(db: Session, *, document_ids: Iterable[int] | None = None) -> list[tuple[VendorPart, str]]:
    """The suggestions nobody has answered, with the vendor's name, oldest first."""
    query = select(VendorPart, Vendor.name).join(Vendor, Vendor.id == VendorPart.vendor_id).where(
        VendorPart.state == PROPOSED).order_by(VendorPart.id)  # fmt: skip
    if document_ids is not None:
        query = query.where(VendorPart.document_id.in_(list(document_ids)))
    return [(part, name) for part, name in db.execute(query)]


def of_vendor(db: Session, vendor_id: int, state: str) -> list[VendorPart]:
    return list(db.scalars(select(VendorPart).where(VendorPart.vendor_id == vendor_id, VendorPart.state == state)
                           .order_by(VendorPart.their_key, VendorPart.id)))  # fmt: skip
