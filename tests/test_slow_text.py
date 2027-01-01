"""Text that is slow to read (DEF-082). Anyone may write the mail the app reads, so every pattern that runs over a whole
message must take time in step with its length. Each function here gets a long message made of one repeated piece, the
kind that makes a careless pattern take minutes. All text is made up."""

from __future__ import annotations

import signal
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date
from typing import Any

import pytest

from po_dashboard.extraction import forwarded, line_numbers, matcher, party, validate, window
from po_dashboard.extraction.in_source import SourceText

LONG = 100_000
MOST_SECONDS = 5  # a slow pattern needs minutes at this length, a sound one well under a second

PIECES = ["> \n", ">\n", ">\r\n", "> ", " ", "\n", "\t", "\u00a0", "a", "1", "1,", "1 ", ".", "*", "-", "a@", "a.", "'",
          "i ", "line ", "line\n", "po ", "po", "from\n", "to ", "Jan ", "12/",
          "system\n", "ai ", "Sales Order 4580000X "]  # fmt: skip
STARTS = ["", "from", "to", "From: ", "sent", "Sent: ", "From: a@", "line", "po", "line no", "system", "qty",
          "qty line", "Vendor: ", "ignore", "PO", "order", "order no", "Sales Order"]  # fmt: skip
AFTER_FROM = "From: a@b.test\n"

READ: dict[str, Any] = {"po_number": "4580000", "lines": [{"line_no": 1, "item": "A-1", "qty": 1}]}
SAID = {"issuer_name": "Example Buyer", "vendor_name": "Globex", "vendor_email": "a@b.test", "vendor_address": "8 Lane"}

FUNCTIONS: dict[str, Callable[[str], Any]] = {
    "from addresses": forwarded.from_addresses,
    "to addresses": lambda t: forwarded.to_addresses(AFTER_FROM + t),
    "sent on": lambda t: forwarded.sent_on(AFTER_FROM + t, date(2026, 11, 9)),
    "below headers": lambda t: forwarded.below_headers(AFTER_FROM + "\n" + t),
    "planted words": validate.has_planted_instruction,
    "line numbers": lambda t: line_numbers.without_unprinted(READ, t),
    "window": window.fit,
    "vendor details": lambda t: party.checked(SAID, t, {"example-buyer.test"}),
    "PO in the thread": lambda t: matcher.names_po(t + " PO 4580000", "4580000X"),
    "dates": lambda t: SourceText(t).dates,
}


class TooSlow(BaseException):
    """Not an Exception, so nothing under test can catch it."""


@contextmanager
def at_most(seconds: float) -> Iterator[None]:
    def stop(*_: Any) -> None:
        raise TooSlow

    before = signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


@pytest.mark.parametrize("name", FUNCTIONS)
def test_long_hostile_text_is_read_in_seconds(name: str) -> None:
    slow: list[tuple[str, str]] = []
    shapes = [("", p) for p in PIECES] + [(s, p) for s in STARTS[1:] for p in (" ", "\n", "a", "1 ", "*")]
    for start, piece in shapes:
        try:
            with at_most(MOST_SECONDS):
                FUNCTIONS[name](start + piece * (LONG // len(piece)) + "x")
        except TooSlow:
            slow.append((start, piece))
    assert not slow
