"""GL-2: the bake-off's own logic (`evals/bakeoff.py`, SCORING.md §8). No call goes to Claude here: the runs are made
from the golden set's own answers, a perfect one for the stronger setting and one with damaged readings for the cheaper,
so these tests check the settings it builds, the money sums, the routing rules, the decision and that the key is never
kept or shown. The real run is the owner's, with the client's bake-off key."""

from __future__ import annotations

import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def bakeoff() -> Any:
    spec = importlib.util.spec_from_file_location("golden_bakeoff", ROOT / "evals" / "bakeoff.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["golden_bakeoff"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def docs(bakeoff: Any) -> list[dict[str, Any]]:
    return list(bakeoff.text_score.load_set(bakeoff.text_score.GOLDEN))


def _plain(answer: Any) -> Any:
    return json.loads(json.dumps(answer, default=lambda v: float(v) if isinstance(v, Decimal) else str(v)))


def _run(
    bakeoff: Any, docs: list[dict[str, Any]], name: str, *, damage: Any = None, dollars: float = 0.01
) -> dict[str, Any]:
    """A pretend finished run: each document read as its own answer file says, damaged where `damage` says so."""
    documents: dict[str, Any] = {}
    for doc in docs:
        answer = _plain(doc["answer"])
        flags: list[str] = []
        if damage is not None:
            answer, flags = damage(doc, answer)
        documents[doc["id"]] = {
            "state": "done", "error": None, "flags": flags, "answer": answer, "tokens": [3000, 1000, 0, 0],
            "seconds": 5.0, "dollars": dollars,
        }  # fmt: skip
    answers = {g: d["answer"] for g, d in documents.items()}
    summary = bakeoff.score(docs, answers, [5.0] * len(docs), {})
    summary.update({"wrong_po": 0, "planted_hidden": 0, "not_read": 0, "seconds_middle": 5.0, "seconds_slowest": 5.0})
    model, _, effort = name.partition(":")
    return {
        "setting": name, "model": model, "effort": effort, "summary": summary, "stopped": None, "documents": documents,
    }  # fmt: skip


def _spreadsheets_lose_their_lines(doc: dict[str, Any], answer: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    if doc["format"] == "xlsx" and answer.get("lines"):
        return {**answer, "lines": []}, ["lines_not_covered"]
    return answer, []


def test_a_setting_is_model_and_effort_and_nothing_else(bakeoff: Any) -> None:
    assert bakeoff.parse_setting("claude-sonnet-5-5:high").name == "claude-sonnet-5-5:high"
    for bad in ("gpt-4:high", "claude-sonnet-5-5", "claude-sonnet-5-5:turbo", ""):
        with pytest.raises(ValueError):
            bakeoff.parse_setting(bad)


def test_the_settings_it_builds_pass_the_gateways_own_rules_and_hold_the_key_only_as_a_file(
    bakeoff: Any, tmp_path: Path
) -> None:
    settings = bakeoff.make_settings(
        bakeoff.parse_setting("claude-haiku-5-5:medium"), tmp_path / "data", tmp_path / "secrets"
    )
    assert (settings.provider, settings.profile, settings.effort) == ("anthropic", "pilot", "medium")
    assert settings.approved_providers == ("anthropic",) and settings.secrets_dir == tmp_path / "secrets"
    assert settings.daily_token_limit == bakeoff.TOKEN_CAP


def test_money_is_tokens_times_the_listed_price_and_every_model_has_one(bakeoff: Any) -> None:
    prices = bakeoff.load_prices()
    assert {"claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"} <= set(prices)
    sonnet = prices["claude-sonnet-5-5"]
    # 1M input at $2, 1M output at $10, 1M cache reads at $0.10, 1M cache writes at $2.50
    assert bakeoff.dollars((1_000_000, 1_000_000, 1_000_000, 1_000_000), sonnet) == pytest.approx(14.60)
    assert prices["claude-haiku-5-5"]["output"] < sonnet["output"] < prices["claude-opus-5-5"]["output"]


def test_the_daily_ceiling_is_a_days_documents_times_three_rounded_up_with_a_floor(bakeoff: Any) -> None:
    assert bakeoff.daily_ceiling(4_000, 50) == 600_000
    assert bakeoff.daily_ceiling(4_001, 50) == 610_000
    assert bakeoff.daily_ceiling(10, 5) == 100_000


def test_a_perfect_run_meets_every_target_and_a_run_that_loses_lines_does_not(
    bakeoff: Any, docs: list[dict[str, Any]]
) -> None:
    good = _run(bakeoff, docs, "claude-sonnet-5-5:high")
    bad = _run(bakeoff, docs, "claude-haiku-5-5:medium", damage=_spreadsheets_lose_their_lines)
    assert bakeoff.meets_targets(good["summary"], invented_limit=10**9, whole_run=True)
    assert not bakeoff.meets_targets(bad["summary"], invented_limit=10**9, whole_run=True)
    assert bad["summary"]["t3"] < 0.95


def test_routing_by_format_rescues_the_cheaper_run_and_costs_less_than_the_stronger_alone(
    bakeoff: Any, docs: list[dict[str, Any]]
) -> None:
    cheap = _run(bakeoff, docs, "claude-haiku-5-5:medium", damage=_spreadsheets_lose_their_lines, dollars=0.001)
    strong = _run(bakeoff, docs, "claude-sonnet-5-5:high", dollars=0.02)
    spreadsheets = sum(1 for d in docs if d["format"] == "xlsx")
    assert spreadsheets > 0
    nothing_helps = bakeoff.route(docs, cheap, strong, bakeoff.Rule(None, ("scan",), False), invented_limit=10**9)
    assert not nothing_helps["meets"]
    by_format = bakeoff.route(docs, cheap, strong, bakeoff.Rule(None, ("scan", "xlsx"), False), invented_limit=10**9)
    by_check = bakeoff.route(docs, cheap, strong, bakeoff.Rule(None, (), True), invented_limit=10**9)
    for result in (by_format, by_check):
        assert result["meets"], result
        assert result["dollars"] < sum(d["dollars"] for d in strong["documents"].values())
    assert by_check["sent_to_strong"] == spreadsheets  # only what the validator doubted
    assert by_format["sent_to_strong"] >= spreadsheets


def test_a_reading_that_failed_always_goes_to_the_stronger_model(bakeoff: Any, docs: list[dict[str, Any]]) -> None:
    cheap = {"state": "failed", "answer": {}, "flags": []}
    rule = bakeoff.Rule(None, (), False)
    assert bakeoff.escalates(rule, docs[0], cheap)
    fine = {"state": "done", "answer": {"lines": [1, 2, 3]}, "flags": ["price_differs"]}
    assert not bakeoff.escalates(rule, {**docs[0], "format": "pdf"}, fine)  # a business flag is not a doubt
    assert bakeoff.escalates(
        bakeoff.Rule(2, (), False), {**docs[0], "format": "pdf"}, fine
    )  # more lines than the limit


def test_the_choice_is_the_cheapest_that_meets_every_target_then_the_faster_and_none_if_nothing_does(
    bakeoff: Any,
) -> None:
    a = {"name": "a", "meets": True, "dollars": 3.0, "seconds_mean": 9.0}
    b = {"name": "b", "meets": True, "dollars": 1.0, "seconds_mean": 9.0}
    c = {"name": "c", "meets": True, "dollars": 1.0, "seconds_mean": 4.0}
    d = {"name": "d", "meets": False, "dollars": 0.1, "seconds_mean": 1.0}
    assert bakeoff.choose([a, b, c, d])["name"] == "c"
    assert bakeoff.choose([d]) is None


def test_the_run_deletes_the_key_never_prints_it_and_the_report_does_not_hold_it(
    bakeoff: Any,
    docs: list[dict[str, Any]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:  # noqa: E501
    key = "sk-ant-api03-" + "k" * 40
    seen: dict[str, Any] = {}

    def fake_run(setting: Any, documents: Any, work: Path, secrets: Path, prices: Any) -> dict[str, Any]:
        seen["file"] = secrets / "anthropic-api-key"
        seen["mode"] = oct(seen["file"].stat().st_mode & 0o777)
        seen["content"] = seen["file"].read_text()
        return _run(bakeoff, documents, setting.name)

    monkeypatch.setattr(bakeoff, "ask_key", lambda: key)
    monkeypatch.setattr(bakeoff, "run_setting", fake_run)
    args = ["--setting", "claude-sonnet-5-5:high", "--only", docs[0]["id"], "--yes"]
    where = ["--resume", str(tmp_path / "work"), "--out", str(tmp_path / "reports")]
    code = bakeoff.main([*args, *where])
    shown = capsys.readouterr()
    assert code == 0
    assert seen["mode"] == "0o400" and key in seen["content"]
    assert not seen["file"].exists() and not seen["file"].parent.exists()  # the temporary folder is gone
    for text in (
        shown.out,
        shown.err,
        *(p.read_text() for p in (tmp_path / "work").rglob("*.json")),
        *(p.read_text() for p in (tmp_path / "reports").iterdir()),
    ):
        assert key not in text and "sk-ant-" not in text
    assert list((tmp_path / "reports").glob("*-bakeoff-partial.md"))
