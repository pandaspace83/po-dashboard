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
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.customers import config
from po_dashboard.db.mail import SourceDocument, SourceMessage
from po_dashboard.extraction.in_source import SourceText
from po_dashboard.intake.store import FileStore

SETTING = "company_domains"
# A mailbox on one of these says nothing about who works at the company.
PUBLIC_DOMAINS = frozenset({
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com", "icloud.com", "me.com",
    "aol.com",
})  # fmt: skip

# Anyone may write the text these read, so each must take time in step with its length, never its square: no pattern
# runs on into the next line, no two neighbouring parts can share the same blanks, and an address starts only at the
# start of a word (DEF-082).
_BLANK = r"[^\S\n]"  # white space, but not a new line
_START = rf"^(?:{_BLANK}|[>*])*"
_COLON = rf"{_BLANK}*(?:\*+{_BLANK}*)?:(.*)$"
_FROM_LINE = re.compile(rf"{_START}from{_COLON}", re.IGNORECASE | re.MULTILINE)
_TO_LINE = re.compile(rf"{_START}(?:to|cc){_COLON}", re.IGNORECASE | re.MULTILINE)
_SENT_LINE = re.compile(rf"{_START}(?:sent|date){_COLON}", re.IGNORECASE | re.MULTILINE)
_ADDRESS = re.compile(r"(?<![A-Za-z0-9._%+'-])[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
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


def below_headers(text: str) -> str:
    """A stored email's text without its own From, To, Subject, Date and Cc lines (`intake.text.message_text` puts them
    first, then an empty line), so what is left to read is what the sender wrote or forwarded."""
    head, gap, rest = text.partition("\n\n")
    return rest if gap and _FROM_LINE.match(head) else text


def to_addresses(text: str) -> list[str]:
    """Every address on a forwarded message's To: and Cc: lines, lower case, in order, each once. Read only when the
    text holds a forwarded From: line, so a "To:" in a letter or a table says nothing."""
    if not _FROM_LINE.search(text):
        return []
    found = [a.lower() for line in _TO_LINE.findall(text) for a in _ADDRESS.findall(line)]
    return list(dict.fromkeys(found))[:MOST_ADDRESSES]


def sent_on(text: str, arrived: date) -> date | None:
    """The day the forwarded message was sent, from its Sent: or Date: line. None unless every such line gives the same
    day, not after the forward arrived and within a year before it: a chain with several dates is not guessed at."""
    if not _FROM_LINE.search(text):
        return None
    days = {day for line in _SENT_LINE.findall(text) for day in SourceText(line).dates}
    day = next(iter(days)) if len(days) == 1 else None
    return day if day is not None and arrived - timedelta(days=365) <= day <= arrived else None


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
