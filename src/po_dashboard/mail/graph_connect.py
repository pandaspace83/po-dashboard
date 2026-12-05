"""Record the Microsoft 365 mailbox the pilot reads (GL-5, ARCHITECTURE §18.5). The install script runs this once, after
the refusal test has passed (`po-dashboard mailbox connect-graph`). There is no sign-in to save: the app signs in as
itself with its certificate. Version 1 reads one mailbox (DEC-33, DEC-101 (4)), so a second address is refused."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.auth import service
from po_dashboard.db.base import utcnow
from po_dashboard.db.mail import Mailbox
from po_dashboard.mail.graph import ADDRESS, GraphError


def connect_graph(db: Session, address: str, *, days: int = 0) -> Mailbox:
    """Save the mailbox, or mark the same one connected again. `days` also reads that many days of older mail."""
    address = address.strip().lower()
    if not ADDRESS.fullmatch(address):
        raise GraphError("The mailbox address is not valid.")
    if not 0 <= days <= 365:
        raise GraphError("The number of days to read back must be between 0 and 365.")
    other = db.scalar(
        select(Mailbox.address).where(
            Mailbox.provider == "graph", Mailbox.state != "disconnected", Mailbox.address != address
        )
    )
    if other is not None:
        raise GraphError("A different Microsoft 365 mailbox is already connected. Disconnect it first.")
    now = utcnow()
    mailbox = db.scalar(select(Mailbox).where(Mailbox.address == address))
    if mailbox is not None and mailbox.provider != "graph":
        raise GraphError("That address is already used by another kind of mailbox.")
    if mailbox is None:
        mailbox = Mailbox(address=address, provider="graph", read_since=now - timedelta(days=days))
        db.add(mailbox)
    mailbox.state, mailbox.connected_at = "connected", now
    # done at the terminal, so no person is attached, as for the `user` commands (DEC-34, NFR-03)
    service.audit(db, "mailbox.connect", None, mailbox.address, after={"provider": "graph", "days": days})
    db.commit()
    return mailbox
