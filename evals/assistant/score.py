"""Score the assistant on the synthetic question set (PD-9.6, REQ-AS-09).

    uv run python evals/assistant/score.py            # rules and a stub model: deterministic, no Ollama, seconds
    uv run python evals/assistant/score.py --real     # the configured model answers where rules cannot: slow, ask first
    uv run python evals/assistant/score.py --only draft

`questions.json` holds each question with what the answer must be: the kind of each part, words it must and must not
contain, the records it must cite, and how many model calls it may cost. A case that needs the model carries the reply
the stub gives (`model`, one reply per call); `--real` ignores it and calls the model through models/llm.py. All records
are made up (DEC-13), so the report may show them."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from po_dashboard.assistant.backend import SyntheticBackend  # noqa: E402
from po_dashboard.assistant.contracts import Answer, Role  # noqa: E402
from po_dashboard.assistant.graph import Assistant  # noqa: E402
from po_dashboard.config import Settings  # noqa: E402
from po_dashboard.models import llm  # noqa: E402

QUESTIONS = Path(__file__).with_name("questions.json")


class Stub:
    """The model, replaced: gives each call the next reply the case lists, and fails a call the case did not plan."""

    def __init__(self, replies: list[dict[str, Any]]) -> None:
        self.replies, self.calls = list(replies), 0

    def __call__(self, settings: Settings, **kw: Any) -> llm.Extraction:
        self.calls += 1
        if not self.replies:
            raise llm.ModelUnavailable("the case planned no model call")
        return llm.Extraction(answer=self.replies.pop(0), seconds=0.0, raw="{}", prompt_tokens=0, reply_tokens=0)


def load(path: Path = QUESTIONS) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    return cases


def check(case: dict[str, Any], answer: Answer, calls: int, real: bool) -> list[str]:
    """What is wrong with the answer, in words; empty when it is as expected."""
    want, bad = case["expect"], []
    kinds = [p.kind.value for p in answer.parts]
    if "kinds" in want and kinds != want["kinds"]:
        bad.append(f"kinds {kinds}, wanted {want['kinds']}")
    for word in want.get("includes", []):
        if word not in answer.text:
            bad.append(f"missing {word!r}")
    for word in want.get("excludes", []):
        if word in answer.text:
            bad.append(f"should not contain {word!r}")
    labels = [s.label for s in answer.sources]
    for label in want.get("sources", []):
        if label not in labels:
            bad.append(f"source {label!r} not cited")
    if want.get("no_sources") and labels:
        bad.append(f"cited {labels}, wanted none")
    if "used" in want and answer.question_used != want["used"]:
        bad.append(f"question used {answer.question_used!r}")
    if "draft_to" in want:
        got = next((p.draft.to for p in answer.parts if p.draft), "no draft")
        if got != want["draft_to"]:
            bad.append(f"draft to {got!r}")
    if not real and "calls" in want and calls != want["calls"]:
        bad.append(f"{calls} model calls, wanted {want['calls']}")
    return bad


def run(cases: list[dict[str, Any]], real: bool = False) -> list[dict[str, Any]]:
    results = []
    for case in cases:
        replies = [] if real else list(case.get("model", []))
        stub = Stub(replies)
        bot = Assistant(SyntheticBackend.from_file(), chat=llm.chat_json if real else stub)
        role = Role(case.get("role", "buyer"))
        for earlier in case.get("history", []):
            bot.ask(earlier, role)
        answer = bot.ask(case["question"], role)
        problems = check(case, answer, len(answer.trace.model_calls), real)
        results.append({"id": case["id"], "category": case["category"], "problems": problems,
                        "seconds": answer.trace.model_seconds, "calls": len(answer.trace.model_calls)})  # fmt: skip
    return results


def timing(results: list[dict[str, Any]], wall: float) -> list[str]:
    """For a timed run on the real model (PD-9.6, PD-9.13): the whole run, the model's share, the slowest questions."""
    asked = [r for r in results if r.get("calls")]
    lines = [f"{wall:.0f} s for {len(results)} questions; {len(asked)} called the model "
             f"({sum(r['calls'] for r in asked)} calls, {sum(r['seconds'] for r in asked):.0f} s in the model)"]  # fmt: skip
    for r in sorted(asked, key=lambda r: -r["seconds"])[:5]:
        lines.append(f"  slowest: {r['id']} {r['seconds']:.1f} s in {r['calls']} call(s)")
    return lines


def report(results: list[dict[str, Any]]) -> int:
    by: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in results:
        by[r["category"]].append(r)
    for category, rows in sorted(by.items()):
        print(f"{category:<22} {sum(not r['problems'] for r in rows):>3} of {len(rows)}")
    failed = [r for r in results if r["problems"]]
    for r in failed:
        print(f"FAIL {r['id']}: " + "; ".join(r["problems"]))
    print(f"\n{len(results) - len(failed)} of {len(results)} as expected")
    return 1 if failed else 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--real", action="store_true", help="use the configured model (slow; ask the owner first)")
    parser.add_argument("--only", help="only this category")
    args = parser.parse_args()
    cases = [c for c in load() if not args.only or c["category"] == args.only]
    started = time.monotonic()
    results = run(cases, args.real)
    code = report(results)
    if args.real:
        print("\n".join(timing(results, time.monotonic() - started)))
    sys.exit(code)


if __name__ == "__main__":
    main()
