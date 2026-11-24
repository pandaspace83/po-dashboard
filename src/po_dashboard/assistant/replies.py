"""The fixed replies for everyday chat (PD-9.15, DEC-79, ARCHITECTURE §17.10).

A sentence that is wholly one of the catalog's phrases, after normalising, gets its fixed reply from `replies.toml`:
no records are read and no model is asked. Matching is whole-sentence only: no substring, no first-word test, no fuzzy
match. An abbreviation matches because it is listed. A reply is a fixed string, so it can never state a PO's status.
"""

from __future__ import annotations

import re
import tomllib
import unicodedata
from dataclasses import dataclass
from functools import cache
from pathlib import Path

CATALOG = Path(__file__).with_name("replies.toml")
GREETING, GREETING_AGAIN = "GREETING", "GREETING_AGAIN"
START_OVER, CANCEL = "START_OVER", "CANCEL"
EMPTY_MESSAGE = "Please enter a message or a PO number."

_QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "‛": "'", "ʼ": "'", "′": "'",
                         "“": '"', "”": '"', "„": '"', "″": '"'})  # fmt: skip


@dataclass(frozen=True)
class Reply:
    id: str
    group: str
    text: str
    phrases: tuple[str, ...]
    after: str | None = None  # the reply this one follows, when it answers a phrase again (GREETING_AGAIN)


def normalise(text: str) -> str:
    """Unicode NFKC, case folded, curly quotes made straight, apostrophes removed, spaces collapsed, and anything that
    is not a letter or a digit removed from either end (punctuation, emoji, repeated marks)."""
    text = unicodedata.normalize("NFKC", text).translate(_QUOTES).casefold().replace("'", "")
    text = " ".join(text.split())
    start, end = 0, len(text)
    while start < end and not text[start].isalnum():
        start += 1
    while end > start and not text[end - 1].isalnum():
        end -= 1
    return text[start:end]


@cache
def catalog() -> tuple[Reply, ...]:
    with CATALOG.open("rb") as handle:
        rows = tomllib.load(handle)["reply"]
    return tuple(
        Reply(r["id"], r["group"], r["text"], tuple(r["phrases"]), r.get("after")) for r in rows
    )


@cache
def _by_phrase() -> dict[str, Reply]:
    found: dict[str, Reply] = {}
    for reply in catalog():
        for phrase in reply.phrases:
            found[normalise(phrase)] = reply
    return found


def by_id(reply_id: str) -> Reply:
    return next(r for r in catalog() if r.id == reply_id)


_PIECES = re.compile(r"\s*,\s*")


def match(sentence: str) -> Reply | None:
    """The reply for a sentence that is wholly one catalog phrase, or wholly several joined by commas ("Hello, how are
    you", "Thanks, bye"), in which case the last one's reply. A comma that joins anything else ("Thank you, but the
    reconciliation is incorrect") matches nothing."""
    phrases = _by_phrase()
    whole = phrases.get(normalise(sentence))
    if whole is not None:
        return whole
    pieces = [normalise(p) for p in _PIECES.split(sentence)]
    if len(pieces) > 1 and all(pieces) and all(p in phrases for p in pieces):
        return phrases[pieces[-1]]
    return None


def reply_to(sentences: list[str], last_reply: str | None = None) -> Reply | None:
    """The reply to a message made only of catalog sentences (the last one's), else None. A greeting right after a
    greeting gets GREETING_AGAIN."""
    if not sentences:
        return None
    found = [match(s) for s in sentences]
    last = found[-1]
    if last is None or any(r is None for r in found):
        return None
    if last.id == GREETING and last_reply in (GREETING, GREETING_AGAIN):
        return by_id(GREETING_AGAIN)
    return last


def is_catalog(sentence: str) -> bool:
    return match(sentence) is not None
