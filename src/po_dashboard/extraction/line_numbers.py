"""A line number counts only when the document prints one (DEC-80 (5), DEF-033). Plain code, no model.

The 14b numbers a document's lines 1, 2, 3 by itself when the document prints no line numbers, whatever the prompt
says (prompt v2 and v3, PD-4.7). Such a number looks real and pairs lines by position, so the app clears every line
number of a document whose text shows no company line numbering: no "Line 2", "PO line 2", "Ln 2" or "Line #2", and no
table header with a Line column. The line is then matched by its item, or left for a person (DEC-54); nothing is
guessed (DEC-09). The check is for the whole document: when it prints line numbers anywhere, the model's numbers stay,
and the matcher still refuses a number whose item is on another PO line (DEC-80 (1)).

Its mistakes fall on the safe side: a real number cleared wrongly only means the line is matched by its item."""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from typing import Any

# "Line 2", "PO line 2", "Ln 2", "Line #2", "Line No. 2", "Line: 2"
_LABEL = re.compile(r"\b(?:po\s*)?(?:line|ln)\b\.?\s*(?:(?:no\.?|#)\s*)?(?::\s*)?\d", re.IGNORECASE)
# a table header row (it names a quantity, item or part) with a Line or PO Line column: first, or between columns
# set apart by a tab, a bar or two spaces; a scan's header often keeps only single spaces, so a first column is enough
_HEADER_FIRST = re.compile(
    r"^[^\S\n]*(?:po\s*)?line(?:\s*no\.?)?\b(?=.*\b(?:qty|quantity|part|item)\b)", re.IGNORECASE | re.MULTILINE
)
_HEADER_BETWEEN = re.compile(
    r"^(?=.*\b(?:qty|quantity|item|part)\b).*(?:[\t|]|  )(?:po\s*)?line(?:\s*no\.?)?(?:[\t|]|  )",
    re.IGNORECASE | re.MULTILINE,
)


def prints_line_numbers(text: str) -> bool:
    """Whether the document's text shows company line numbering anywhere."""
    return bool(_LABEL.search(text) or _HEADER_FIRST.search(text) or _HEADER_BETWEEN.search(text))


def without_unprinted(answer: Mapping[str, Any], text: str) -> dict[str, Any] | None:
    """A copy of the answer with every line number cleared, when the text prints none and the answer has one; else
    None (nothing to change)."""
    lines = [line for line in answer.get("lines") or [] if isinstance(line, dict)]
    if not any(line.get("line_no") is not None for line in lines) or prints_line_numbers(text):
        return None
    cleared = copy.deepcopy(dict(answer))
    for line in cleared.get("lines") or []:
        if isinstance(line, dict):
            line["line_no"] = None
    return cleared
