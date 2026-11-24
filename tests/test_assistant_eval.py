"""PD-9.6: the evaluation set, and the guards that keep the assistant read-only, mail-free and local (REQ-AS-03,
REQ-AS-08, DEC-64, DEC-65). The model is the set's stub; no Ollama is needed."""

from __future__ import annotations

import ast
import importlib.util
import socket
import sys
from pathlib import Path
from typing import Any

import pytest

from po_dashboard.assistant import backend as records
from po_dashboard.assistant.contracts import AnswerKind

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "po_dashboard" / "assistant"


def _scorer() -> Any:
    spec = importlib.util.spec_from_file_location("assistant_score", ROOT / "evals" / "assistant" / "score.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["assistant_score"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def scorer() -> Any:
    return _scorer()


def test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected(scorer: Any) -> None:
    cases = scorer.load()
    assert len(cases) >= 80 and len({c["id"] for c in cases}) == len(cases)
    categories = {c["category"] for c in cases}
    assert categories >= {
        "direct", "summary", "draft", "ambiguous", "compound", "history", "identifiers", "rewrite", "evidence",
        "planted", "admin", "change", "outside", "chat",
    }  # fmt: skip
    assert all({"id", "category", "question", "expect"} <= set(c) for c in cases)
    failed = [r for r in scorer.run(cases) if r["problems"]]
    assert failed == [], failed


def test_the_scorer_notices_a_wrong_answer(scorer: Any) -> None:
    case = {"id": "X", "category": "direct", "question": "Why is PO-1005 flagged?",
            "expect": {"kinds": ["insufficient"], "includes": ["never"], "excludes": ["3 days late"],
                       "sources": ["PO-9"], "calls": 1}}  # fmt: skip
    (result,) = scorer.run([case])
    assert len(result["problems"]) == 5


def test_the_set_holds_only_made_up_data(scorer: Any) -> None:
    text = (ROOT / "evals" / "assistant" / "questions.json").read_text()
    import re

    addresses = re.findall(r"[\w.+-]+@[\w.-]+", text)
    assert addresses and all(a.endswith(".example.com") for a in addresses)  # DEC-13: made-up addresses only


# ---------------------------------------------------------------------------------------------------------------------
# Read-only by construction, no mail, no outside connection

FORBIDDEN = (
    "po_dashboard.mail", "po_dashboard.intake", "po_dashboard.scheduler", "po_dashboard.ledger.events",
    "po_dashboard.ledger.orders", "po_dashboard.ledger.closing", "po_dashboard.ledger.quickbooks",
    "po_dashboard.quickbooks.sales_import", "po_dashboard.quickbooks.reconciliation.store",
    "po_dashboard.extraction.review", "po_dashboard.auth", "po_dashboard.db.session", "po_dashboard.ledger.followups",
    "po_dashboard.ledger.vendors", "po_dashboard.ledger.drafts.facts_for", "po_dashboard.rules",
    "smtplib", "imaplib", "poplib", "socket", "ssl", "urllib", "requests", "httpx", "http.client",
    "langsmith", "langchain_ollama", "langchain_openai", "langchain_anthropic",
)  # fmt: skip


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
            found |= {f"{node.module}.{a.name}" for a in node.names}
    return found


# The one exception: the live adapter reads the reconciliation through `store.current`, which works today's result out
# without writing (DEC-77 (3)); its `run`, which writes, stays out of reach (test_assistant_live checks the names).
STORE = "po_dashboard.quickbooks.reconciliation.store"
ALLOWED = {"live.py": {STORE, f"{STORE}.current"}}


def test_the_assistant_package_imports_nothing_that_writes_sends_mail_or_reaches_out() -> None:
    files = sorted(PACKAGE.glob("*.py"))
    assert len(files) >= 9
    for path in files:
        allowed = ALLOWED.get(path.name, set())
        bad = [
            i for i in _imports(path) if any(i == f or i.startswith(f + ".") for f in FORBIDDEN) and i not in allowed
        ]
        assert bad == [], f"{path.name} imports {bad}"


def test_the_assistants_one_way_to_the_model_is_the_gateway() -> None:
    for path in sorted(PACKAGE.glob("*.py")):
        calls = {i for i in _imports(path) if i.startswith("po_dashboard.models")}
        assert calls <= {"po_dashboard.models", "po_dashboard.models.llm"}, path.name


def test_the_read_interface_has_no_method_that_writes_and_none_that_takes_sql() -> None:
    methods = {n for n in vars(records.RecordsBackend) if not n.startswith("_")}
    assert methods == {
        "as_of", "names", "po_status", "open_items", "customer_orders", "exceptions", "uploads", "vendor_performance",
        "alerts",
    }
    for name in ("SyntheticBackend",):
        public = {n for n, v in vars(getattr(records, name)).items() if callable(v) and not n.startswith("_")}
        assert public <= methods | {"from_file"}
    words = ("write", "insert", "update", "delete", "execute", "commit", "send", "sql")
    assert not [m for m in methods if any(w in m for w in words)]


def test_a_whole_run_of_the_set_makes_no_network_connection_at_all(
    scorer: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    attempts: list[Any] = []

    def refuse(self: socket.socket, address: Any, *args: Any) -> None:
        attempts.append(address)
        raise OSError("no outside connection in this test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", lambda self, address: attempts.append(address) or 1)
    results = scorer.run(scorer.load())
    assert attempts == [] and not [r for r in results if r["problems"]]


def test_a_stopped_model_never_turns_a_question_the_rules_can_decide_into_an_error(scorer: Any) -> None:
    from po_dashboard.assistant.backend import SyntheticBackend
    from po_dashboard.assistant.graph import Assistant
    from po_dashboard.models import llm

    def down(*_a: Any, **_k: Any) -> Any:
        raise llm.ModelUnavailable("down")

    bot = Assistant(SyntheticBackend.from_file(), chat=down)
    ruled = [c for c in scorer.load() if not c.get("model") and not c.get("history")]
    assert len(ruled) >= 60
    for case in ruled:
        got = bot.ask(case["question"], scorer.Role(case.get("role", "buyer")), thread=case["id"])
        assert all(p.kind is not AnswerKind.UNAVAILABLE for p in got.parts), case["id"]
