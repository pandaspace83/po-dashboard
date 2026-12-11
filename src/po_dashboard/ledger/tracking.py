"""Links to the carrier's own tracking page. The app makes no carrier request itself (DEC-01, DEC-40): the person's
browser opens the link when they click it.

The carrier is the one the vendor's document names. When it names none, or one we do not know, a number whose shape
belongs to only one carrier (UPS "1Z...", a long USPS number starting with 9) is sent to that carrier, and any other
number to a web search for it, which is what a person would do by hand (owner, 2026-12-11)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote

PLAIN_NUMBER = re.compile(r"[A-Za-z0-9]{6,40}")
CARRIERS = (
    ("ups", "UPS", "https://www.ups.com/track?tracknum={}", ("ups", "united parcel")),
    ("fedex", "FedEx", "https://www.fedex.com/fedextrack/?trknbr={}", ("fedex", "fed ex", "federal express")),
    ("usps", "USPS", "https://tools.usps.com/go/TrackConfirmAction?tLabels={}", ("usps", "postal", "u.s. mail")),
    ("dhl", "DHL", "https://www.dhl.com/global-en/home/tracking.html?tracking-id={}", ("dhl",)),
)
SEARCH = "https://www.google.com/search?q={}"
UPS_SHAPE = re.compile(r"1Z[0-9A-Z]{16}", re.IGNORECASE)
USPS_SHAPE = re.compile(r"9[1-5]\d{18,24}")


@dataclass(frozen=True)
class TrackLink:
    number: str  # as the document printed it
    url: str | None  # None when the number is not a plain tracking number
    carrier: str | None  # the carrier the link goes to; None for a search
    guessed: bool  # the carrier came from the shape of the number, not from the document


def _clean(number: str) -> str:
    return re.sub(r"[\s-]", "", number)


def _pattern(key: str) -> tuple[str, str]:
    for name, label, pattern, _aliases in CARRIERS:
        if name == key:
            return label, pattern
    raise KeyError(key)


def _named(carrier: str | None) -> str | None:
    lowered = (carrier or "").casefold()
    for key, _label, _url, aliases in CARRIERS:
        if any(alias in lowered for alias in aliases):
            return key
    return None


def _from_shape(number: str) -> str | None:
    if UPS_SHAPE.fullmatch(number):
        return "ups"
    if USPS_SHAPE.fullmatch(number):
        return "usps"
    return None


def track_link(carrier: str | None, number: str | None) -> TrackLink | None:
    """The link for one tracking number, or None when there is no number."""
    if not number or not number.strip():
        return None
    shown = number.strip()
    digits = _clean(shown)
    if not PLAIN_NUMBER.fullmatch(digits):
        return TrackLink(shown, None, None, False)
    key, guessed = _named(carrier), False
    if key is None:
        key, guessed = _from_shape(digits), True
    if key is None:
        return TrackLink(shown, SEARCH.format(quote(f"{digits} tracking", safe="")), None, False)
    label, pattern = _pattern(key)
    return TrackLink(shown, pattern.format(quote(digits, safe="")), label, guessed)


def tracking_url(carrier: str | None, number: str | None) -> str | None:
    """The link's address alone, or None."""
    link = track_link(carrier, number)
    return link.url if link else None
