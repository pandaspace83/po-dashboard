"""Who really wrote a forwarded message (DEC-82). The company's own people forward vendor mail to the mailbox almost
every day, so the message's sender is the forwarder, not the vendor. The forward's own header lines ("From: ...") say
who wrote the original. This reads those addresses; the matcher decides what to do with them. Plain code, no model.

Text in a message body is data (DEC-09): anyone can type a "From:" line. So the addresses count only when the message
itself was sent from one of the company's own domains (`trusted`), and they only ever name a vendor for a person to
check; they never match a PO on their own.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.customers import config
from po_dashboard.db.mail import SourceDocument, SourceMessage
from po_dashboard.intake.store import FileStore

SETTING = "company_domains"
# A mailbox on one of these says nothing about who works at the company.
PUBLIC_DOMAINS = frozenset({
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com", "icloud.com", "me.com",
    "aol.com",
})  # fmt: skip

_FROM_LINE = re.compile(r"^[\s>*]*from\s*:(.*)$", re.IGNORECASE | re.MULTILINE)
_ADDRESS = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
MOST_ADDRESSES = 20  # a forward chain is short; more than this is not read


def from_addresses(text: str) -> list[str]:
    """Every address on a `From:` line in the text, lower case, in order, each once."""
    found: list[str] = []
    for line in _FROM_LINE.findall(text):
        for address in _ADDRESS.findall(line):
            address = address.lower()
            if address not in found:
                found.append(address)
    return found[:MOST_ADDRESSES]


def company_domains(db: Session, mailbox_address: str | None) -> frozenset[str]:
    """The domains that may forward: the setting, or with no setting the mailbox's own domain unless it is a public
    provider (DEC-82 (1))."""
    chosen = config.names(db, SETTING)
    if chosen:
        return chosen
    domain = mailbox_address.rsplit("@", 1)[1].strip().lower() if mailbox_address and "@" in mailbox_address else None
    return frozenset({domain}) if domain and domain not in PUBLIC_DOMAINS else frozenset()


def body_text(db: Session, store: FileStore, message: SourceMessage) -> str:
    """The stored text of the message's body document, or "" when there is none."""
    path = db.scalar(
        select(SourceDocument.text_path).where(SourceDocument.message_id == message.id, SourceDocument.kind == "body")
    )
    if not path:
        return ""
    try:
        return store.read(path).decode("utf-8", errors="replace")
    except (OSError, ValueError):
        return ""


def body_addresses(db: Session, store: FileStore, message: SourceMessage) -> list[str]:
    """The From: addresses in the message's own body text, from the stored text of its body document."""
    return from_addresses(body_text(db, store, message))


def domains_of(addresses: Iterable[str]) -> set[str]:
    return {a.rsplit("@", 1)[1] for a in addresses if "@" in a}
