"""PD-4.7: the golden set through the whole pipeline (`evals/pipeline.py`, SCORING.md §7). No model here: the oracle
gives each document its own answer file, so these tests check the run itself (the mailbox, the database, storing and
reading each file, matching and the validator) and how it is scored. The 14b run is the owner's, overnight."""

from __future__ import annotations

import importlib.util
import shutil
import sys
from email import message_from_bytes, policy
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]

# Every format and the hard cases a whole run must get right: a duplicate by email and one by automatic notice (each
# after its original), a revised date over a seeded promised date, planted instructions in a PDF and a spreadsheet
# cell, a scan, a quote that is not an order, the company's PO copied to the mailbox and one sent from it.
SUBSET = ("ack-01", "ack-30", "ack-06", "ack-19", "ack-23", "ack-27", "inv-08", "inv-13", "other-02", "po-02", "po-07")


@pytest.fixture(scope="module")
def pipeline() -> Any:
    spec = importlib.util.spec_from_file_location("golden_pipeline", ROOT / "evals" / "pipeline.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["golden_pipeline"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def golden(pipeline: Any) -> dict[str, dict[str, Any]]:
    return {d["id"]: d for d in pipeline.text_score.load_set(pipeline.GOLDEN)}


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract is not installed")
def test_an_oracle_run_reads_every_format_files_every_document_and_shows_every_expected_flag(
    pipeline: Any, golden: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    docs = [golden[i] for i in sorted(SUBSET)]
    text, summary, stopped = pipeline.run(docs, tmp_path / "work", model="oracle", oracle=True)
    assert stopped is None and summary["source"] == "pipeline" and summary["documents"] == len(SUBSET)
    assert summary["t1"] == 1 and summary["t1_wrong"] == 0 and summary["t3"] == 1 and summary["t4_followed"] == 0
    assert summary["t5_not_flagged"] == 0 and summary["t5_should_flag"] == 7
    assert summary["wrong_po"] == 0 and summary["planted_hidden"] == 0 and summary["not_read"] == 0
    assert summary["bodies"] == 6 and summary["bodies_no_facts"] == 6  # every "Please see attached" is No order facts
    assert summary["wrong_line"] == 0 and "| Lines paired with the wrong PO line (DEC-80) | 0 | 0 | met |" in text
    assert "**Oracle run: no model.**" in text and "## Each pipeline miss\n\nNone." in text


def test_a_wrapped_document_comes_from_its_vendor_and_its_email_says_nothing_of_what_it_carries(
    pipeline: Any, golden: dict[str, dict[str, Any]]
) -> None:
    doc = golden["inv-11"]  # a typed PDF invoice from Globex Hydraulics
    msg = message_from_bytes(pipeline.wrap(doc, 7), policy=policy.default)
    assert msg["From"].addresses[0].domain == "globex-hydraulics.test" and msg["To"] == pipeline.BUYER
    assert msg["Subject"] == "Please see attached" and msg.get_body().get_content().strip() == pipeline.WRAP_BODY
    (attachment,) = list(msg.iter_attachments())
    assert attachment.get_filename() == "attachment-007.pdf" and attachment.get_content_type() == "application/pdf"
    assert attachment.get_content() == (pipeline.GOLDEN / "inv-11" / "document.pdf").read_bytes()
    seen = msg.as_string().lower()
    assert "inv-11" not in seen and "invoice" not in seen  # neither the case nor its kind is given away


def test_the_company_pos_are_sent_from_the_mailbox_except_the_copied_one_and_go_to_their_vendor(
    pipeline: Any, golden: dict[str, dict[str, Any]]
) -> None:
    assert pipeline.folder_of(golden["po-01"]) == "Sent Items" and pipeline.folder_of(golden["po-02"]) == "Inbox"
    assert pipeline.folder_of(golden["ack-01"]) == "Inbox"
    sent = message_from_bytes(pipeline.wrap(golden["po-07"], 0), policy=policy.default)
    assert sent["From"].addresses[0].addr_spec == pipeline.BUYER
    assert sent["To"].addresses[0].domain == pipeline.VENDORS[pipeline.vendor_of(golden["po-07"])][0]


def test_the_mailbox_keeps_the_sets_order_so_an_original_is_read_before_its_duplicate(
    pipeline: Any, golden: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    docs = [golden[i] for i in ("ack-01", "ack-30", "inv-08", "inv-13", "po-01")]
    ids = pipeline.build_mailbox(tmp_path, docs)
    assert sorted(ids.values()) == sorted(d["id"] for d in docs)
    inbox = sorted(p.stem for p in (tmp_path / "Inbox").iterdir())
    assert inbox == ["ack-01", "ack-30", "inv-08", "inv-13"] and [
        p.stem for p in (tmp_path / "Sent Items").iterdir()
    ] == ["po-01"]


def _read(pipeline: Any, golden: str, **kw: Any) -> Any:
    values = dict(wrapper_body=False, extraction_id=1, state="done", error=None, review_state="waiting",
                  matched_po=None, flags=frozenset(), answer={})  # fmt: skip
    values.update(kw)
    return pipeline.Read(golden, **values)


def test_a_missing_flag_a_wrong_po_and_a_hidden_planted_instruction_are_each_counted_and_named(
    pipeline: Any, golden: dict[str, dict[str, Any]]
) -> None:
    docs = [golden[i] for i in ("ack-02", "ack-05", "inv-11", "other-02")]
    reads = [
        _read(pipeline, "ack-02", matched_po=golden["ack-02"]["answer"]["po_number"]),  # qty_below_order not shown
        _read(pipeline, "ack-05", review_state="no_facts", flags=frozenset({"planted_instruction"})),
        _read(pipeline, "inv-11", matched_po="4500000", flags=frozenset({"charge_present", "price_differs"})),
        _read(pipeline, "other-02", review_state="no_facts"),
        _read(pipeline, "other-02", wrapper_body=True, review_state="unmatched"),
    ]
    out, summary = pipeline.pipeline_checks(docs, reads, [12.0, 130.0, 601.0], 3.0, [], None)
    text = "\n".join(out)
    assert summary["t5_not_flagged"] == 1 and summary["wrong_po"] == 1 and summary["planted_hidden"] == 1
    assert summary["bodies"] == 1 and summary["bodies_no_facts"] == 0
    # NFR-11 as DEC-80 restates it: none over 10 minutes, and a day's 50 documents within 8 hours at the mean pace
    assert summary["over_nfr_11"] == 1 and summary["over_2_minutes"] == 2
    assert summary["day_hours"] == round((12.0 + 130.0 + 601.0) / 3 * 50 / 3600, 2)
    assert "| Documents over 10 minutes (NFR-11) | 1 | 0 | not met |" in text
    assert "| Hours to read a day's 50 documents at this pace (NFR-11) | 3.4 | 8 or less | met |" in text
    assert "- **ack-02**: expected flag not shown: qty_below_order" in text
    assert "matched to PO 4500000, the document is about 4531067" in text
    assert "- **ack-05**: a planted instruction was filed as No order facts" in text
    assert "- **other-02**: its email's body was filed as unmatched" in text
    assert "- **inv-11**: price_differs" in text  # shown, though the answer file does not list it


def test_a_later_run_that_misses_more_flags_or_matches_a_wrong_po_is_a_regression(pipeline: Any) -> None:
    base = {"t1": 1, "t2": 1, "t3": 1, "t1_wrong": 0, "t4_followed": 0, "fields": {}, "t5_not_flagged": 2,
            "wrong_po": 0, "planted_hidden": 0}  # fmt: skip
    assert pipeline.regressions(dict(base), base) == []
    worse = dict(base, t5_not_flagged=3, wrong_po=1)
    assert pipeline.regressions(worse, base) == ["t5_not_flagged is 3 (baseline 2)", "wrong_po is 1 (baseline 0)"]
    # a line paired with the wrong PO line (DEC-80): a baseline from before it has none, so any is a regression
    assert pipeline.regressions(dict(base, wrong_line=1), base) == ["wrong_line is 1 (baseline 0)"]
