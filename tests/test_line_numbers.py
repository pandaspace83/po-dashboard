"""A line number counts only when the document prints one (DEC-80 (5), DEF-033). No model: made-up texts and the
golden set's own texts (DEC-13)."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

import pytest

from po_dashboard.extraction import schema
from po_dashboard.extraction.line_numbers import prints_line_numbers, without_unprinted
from test_golden_set import GOLDEN


@pytest.mark.parametrize(
    "text",
    [
        "Line 2  BLT-M8x40  100 EA",
        "PO line 3: 40 EA SEAL-22",
        "Ln 4 NUT-M8 10 BOX",
        "Line #5 FLG-DN50 60 EA",
        "Line No. 6 GSK-G9 30 EA",
        "Line\tPart No\tDescription\tQty\n1\tBRG-6204\tBall bearing\t200",
        "Part No  Line  Qty\nBRG-6204  1  200",
        "Line Part No Description Qty\n1 BRG-6204 Ball bearing 200",  # a scan's header, single spaces only
        "PO Line | Item | Quantity\n1 | BRG-6204 | 200",
    ],
)
def test_company_line_numbering_is_seen_however_it_is_printed(text: str) -> None:
    assert prints_line_numbers(text)


@pytest.mark.parametrize(
    "text",
    [
        "Part No\tDescription\tQty\tUoM\nFLT-OIL7\tOil filter 7\t10\tEA",
        "Pos 10: 4 EA ABC-12\nPos 20: 2 EA ABC-14",  # the vendor's own numbering is not a PO line (prompt v2)
        "Item\tPart\tQty\n10\tABC-12\t4",
        "Quantity reduced on one line; the balance will follow.",  # "line" in a sentence is not a label
        "Thanks, received.",
        "",
    ],
)
def test_a_text_with_no_company_line_numbering_is_seen_as_such(text: str) -> None:
    assert not prints_line_numbers(text)


def _answer(*numbers: int | None) -> dict[str, Any]:
    return {"doc_type": "invoice", "po_number": "4533022",
            "lines": [{"line_no": n, "item": f"P-{i}", "qty": Decimal(5)} for i, n in enumerate(numbers)]}  # fmt: skip


def test_numbers_are_cleared_only_when_the_document_prints_none_and_the_answer_has_some() -> None:
    made_up = _answer(1, 2)
    cleared = without_unprinted(made_up, "Part No  Qty\nSEAL-22  500\nPIN-D6  80")
    assert cleared is not None and [x["line_no"] for x in cleared["lines"]] == [None, None]
    assert [x["line_no"] for x in made_up["lines"]] == [1, 2]  # the model's answer itself is not changed
    assert cleared["lines"][0]["item"] == "P-0" and cleared["po_number"] == "4533022"  # nothing else is
    assert without_unprinted(made_up, "Line 1 SEAL-22 500\nLine 3 PIN-D6 80") is None  # printed: kept as given
    assert without_unprinted(_answer(None, None), "Part No  Qty") is None  # nothing to clear
    assert without_unprinted({"doc_type": "other"}, "") is None


def _golden() -> list[tuple[str, list[str], list[dict[str, Any]], str]]:
    out = []
    for folder in sorted(p for p in GOLDEN.iterdir() if (p / "answer.json").exists()):
        case = json.loads((folder / "answer.json").read_text(encoding="utf-8"))
        text = (folder / "text.txt").read_text(encoding="utf-8", errors="replace")
        out.append((case["id"], case["tags"], case["answer"].get("lines") or [], text))
    return out


def test_on_the_golden_set_no_real_line_number_is_cleared_and_every_unnumbered_document_is_seen() -> None:
    # the evidence for DEC-80 (5): over all 100 made-up documents, a document whose answer has line numbers always
    # shows them in its text (OCR included), and each document made with no line numbers shows none
    cases = _golden()
    assert len(cases) == 100
    numbered = [(i, text) for i, _, lines, text in cases if any(x.get("line_no") is not None for x in lines)]
    wrongly_cleared = [i for i, text in numbered if not prints_line_numbers(text)]
    missed = [i for i, tags, _, text in cases if "no_lineno" in tags and prints_line_numbers(text)]
    assert wrongly_cleared == [] and missed == []
    assert sum(1 for _, tags, _, _ in cases if "no_lineno" in tags) == 9


def test_an_answer_the_app_changed_is_written_with_its_decimals_exactly_as_read() -> None:
    raw = ('{"total": 1234.5000, "lines": [{"line_no": 1, "qty": 10, "unit_price": 14.90, '
           '"item": "Müller \\"A\\""}, {"line_no": null, "qty": 0.5, "unit_price": -662.50}], '
           '"tracking_numbers": ["1Z 999"], "x": true}')
    value = schema.parse_answer(raw)
    written = schema.dump_answer(value)
    assert schema.parse_answer(written) == value
    assert "1234.5000" in written and "14.90" in written and "-662.50" in written
    for case in _golden():  # every golden answer survives the round trip
        answer = schema.parse_answer(json.dumps(json.loads((GOLDEN / case[0] / "answer.json").read_text())["answer"]))
        assert schema.parse_answer(schema.dump_answer(answer)) == answer
