"""The Anthropic provider behind the gateway (GL-4, DEC-98, ARCHITECTURE §18.6), against a pretend API. Nothing here
reaches Anthropic: the SDK is given an HTTP client whose transport answers in the test."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import httpx2
import pytest

from po_dashboard.config import EFFORTS, ConfigError, Settings
from po_dashboard.extraction import prompts, schema
from po_dashboard.models import llm

KEY = "sk-ant-api03-TEST-KEY-NEVER-SHOWN"
MODEL = "claude-sonnet-5-5"
DOCUMENT = "PURCHASE ORDER 4500123 secret-document-words"
ANSWER = {
    "doc_type": "other", "po_number": None, "vendor_order_number": None, "invoice_number": None,
    "invoice_date": None, "carrier": None, "tracking_numbers": [], "ship_date": None, "arrival_date": None,
    "lines": [], "charges": [], "total": None,
}  # fmt: skip


def pilot(tmp_path: Path, *, key: str | None = KEY, **changes: Any) -> Settings:
    secrets = tmp_path / "secrets"
    secrets.mkdir(parents=True, exist_ok=True)
    if key is not None and not (secrets / llm.ANTHROPIC_KEY).exists():
        (secrets / llm.ANTHROPIC_KEY).write_text(key, encoding="utf-8")
        (secrets / llm.ANTHROPIC_KEY).chmod(0o400)
    values: dict[str, Any] = dict(
        profile="pilot", https=True, secrets_dir=secrets, allowed_hosts=("po.client.example",),
        provider="anthropic", approved_providers=("anthropic",), model=MODEL, effort="low",
        daily_token_limit=1_000_000, data_dir=tmp_path / "data",
    )  # fmt: skip
    return Settings(**(values | changes))


def message(text: str = json.dumps(ANSWER), *, stop: str = "end_turn", usage: dict[str, int] | None = None,
            status: int = 200) -> httpx2.Response:  # fmt: skip
    body = {
        "id": "msg_01", "type": "message", "role": "assistant", "model": MODEL,
        "content": [{"type": "text", "text": text}], "stop_reason": stop, "stop_sequence": None,
        "usage": usage or {"input_tokens": 120, "output_tokens": 80, "cache_read_input_tokens": 2000,
                           "cache_creation_input_tokens": 0},
    }  # fmt: skip
    return httpx2.Response(status, json=body, headers={"request-id": "req_011CTEST"})


def error(status: int, kind: str, headers: dict[str, str] | None = None) -> httpx2.Response:
    body = {"type": "error", "error": {"type": kind, "message": f"provider words {DOCUMENT}"}}
    return httpx2.Response(status, json=body, headers=headers or {})


class Pretend:
    def __init__(self, *answers: httpx2.Response) -> None:
        self.answers = list(answers)
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.answers.pop(0) if self.answers else message()

    def body(self, n: int = 0) -> dict[str, Any]:
        return json.loads(self.requests[n].content)


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Pretend]:
    waits: list[float] = []
    monkeypatch.setattr(llm, "sleep", waits.append)
    monkeypatch.setattr(llm, "_waiting", None)

    def install(*answers: httpx2.Response) -> Pretend:
        pretend = Pretend(*answers)
        pretend.waits = waits  # type: ignore[attr-defined]
        monkeypatch.setattr(llm, "http_client", httpx2.Client(transport=httpx2.MockTransport(pretend)))
        return pretend

    return install


# ---- the call


def test_a_document_is_read_with_the_fixed_host_the_key_the_cache_and_the_closed_schema(
    tmp_path: Path, api: Callable[..., Pretend], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://elsewhere.example")  # an environment variable cannot redirect it
    pretend = api()
    got = llm.extract(pilot(tmp_path), DOCUMENT)
    assert got.answer["doc_type"] == "other"
    request = pretend.requests[0]
    assert request.method == "POST" and str(request.url) == "https://api.anthropic.com/v1/messages"
    assert request.headers["x-api-key"] == KEY
    body = pretend.body()
    assert body["model"] == MODEL and body["max_tokens"] == llm.ANTHROPIC_REPLY_TOKENS
    assert body["system"] == [{"type": "text", "text": prompts.SYSTEM, "cache_control": {"type": "ephemeral"}}]
    assert body["messages"] == [{"role": "user", "content": prompts.fence(DOCUMENT)}]  # fenced as data (DEC-09)
    assert body["output_config"]["effort"] == "low"
    assert body["output_config"]["format"] == {
        "type": "json_schema", "schema": llm.strict_schema(schema.EXTRACTION_SCHEMA)}  # fmt: skip
    # current Claude models take no temperature; no fallback to another model (DEC-98 (3)); no thinking setting
    assert not {"temperature", "top_p", "top_k", "thinking", "fallbacks", "stream"} & set(body)


def test_each_call_is_recorded_without_its_text(tmp_path: Path, api: Callable[..., Pretend]) -> None:
    api()
    record = llm.extract(pilot(tmp_path), DOCUMENT).record()
    assert record == {
        "provider": "anthropic", "model": MODEL, "prompt_tokens": 120, "reply_tokens": 80, "cache_read_tokens": 2000,
        "cache_write_tokens": 0, "retries": 0, "request_id": "req_011CTEST", "stop_reason": "end_turn",
    }  # fmt: skip


def test_the_closed_schema_closes_every_object_and_leaves_the_original_alone() -> None:
    before = json.dumps(schema.EXTRACTION_SCHEMA, sort_keys=True)
    closed = llm.strict_schema(schema.EXTRACTION_SCHEMA)
    assert json.dumps(schema.EXTRACTION_SCHEMA, sort_keys=True) == before
    assert closed["additionalProperties"] is False
    assert closed["properties"]["lines"]["items"]["additionalProperties"] is False
    assert closed["properties"]["charges"]["items"]["additionalProperties"] is False


def test_a_question_goes_through_the_same_door(tmp_path: Path, api: Callable[..., Pretend]) -> None:
    pretend = api(message('{"intent": "status"}'))
    got = llm.chat_json(pilot(tmp_path), system="S", user="Q", json_schema={"type": "object", "properties": {}})
    assert got.answer == {"intent": "status"} and got.call.provider == "anthropic"
    assert pretend.body()["max_tokens"] == llm.ANTHROPIC_REPLY_TOKENS  # room for thinking, whatever the caller asked


# ---- retries: 429, 529 and 5xx only, at most three, counted


def test_busy_answers_are_retried_honouring_retry_after_and_the_count_is_kept(
    tmp_path: Path, api: Callable[..., Pretend]
) -> None:
    pretend = api(error(429, "rate_limit_error", {"retry-after": "7"}), error(529, "overloaded_error"), message())
    got = llm.extract(pilot(tmp_path), DOCUMENT)
    assert got.call.retries == 2 and len(pretend.requests) == 3
    assert pretend.waits[0] == 7.0 and len(pretend.waits) == 2  # type: ignore[attr-defined]


def test_after_three_retries_the_document_waits_and_the_banner_has_a_reason(
    tmp_path: Path, api: Callable[..., Pretend]
) -> None:
    pretend = api(*[error(503, "api_error")] * 4)
    with pytest.raises(llm.ModelUnavailable):
        llm.extract(pilot(tmp_path), DOCUMENT)
    assert len(pretend.requests) == 4 and llm.waiting_reason()
    llm.extract(pilot(tmp_path), DOCUMENT)  # the next call works: the reason goes
    assert llm.waiting_reason() is None


def test_a_refused_request_is_not_retried_and_says_nothing_from_the_reply(
    tmp_path: Path, api: Callable[..., Pretend]
) -> None:
    pretend = api(error(400, "invalid_request_error"))
    with pytest.raises(llm.ModelError) as caught:
        llm.extract(pilot(tmp_path), DOCUMENT)
    assert not isinstance(caught.value, llm.ModelUnavailable) and len(pretend.requests) == 1
    assert "secret-document-words" not in str(caught.value) and KEY not in str(caught.value)


def test_a_refused_key_makes_documents_wait_rather_than_fail(tmp_path: Path, api: Callable[..., Pretend]) -> None:
    for status, kind in ((401, "authentication_error"), (403, "permission_error")):
        pretend = api(error(status, kind))
        with pytest.raises(llm.ModelUnavailable) as caught:
            llm.extract(pilot(tmp_path), DOCUMENT)
        assert len(pretend.requests) == 1 and KEY not in str(caught.value)


def test_no_key_means_no_call(tmp_path: Path, api: Callable[..., Pretend]) -> None:
    pretend = api()
    with pytest.raises(llm.ModelUnavailable):
        llm.extract(pilot(tmp_path, key=None), DOCUMENT)
    assert pretend.requests == []


# ---- replies a person must read instead


def test_a_refusal_goes_to_a_person_and_no_other_model_is_tried(tmp_path: Path, api: Callable[..., Pretend]) -> None:
    pretend = api(message("", stop="refusal"))
    with pytest.raises(llm.BadAnswer):
        llm.extract(pilot(tmp_path), DOCUMENT)
    assert len(pretend.requests) == 1


def test_a_reply_cut_off_at_the_limit_is_a_bad_answer(tmp_path: Path, api: Callable[..., Pretend]) -> None:
    api(message('{"doc_type": "inv', stop="max_tokens"))
    with pytest.raises(llm.BadAnswer):
        llm.extract(pilot(tmp_path), DOCUMENT)


def test_a_reading_queued_for_the_local_model_is_not_sent_to_claude(
    tmp_path: Path, api: Callable[..., Pretend]
) -> None:
    pretend = api()
    with pytest.raises(llm.ModelError):
        llm.extract(pilot(tmp_path), DOCUMENT, model="qwen2.5:14b-instruct")
    assert pretend.requests == []


# ---- the daily ceiling


def test_past_the_daily_ceiling_documents_wait_until_the_next_day(
    tmp_path: Path, api: Callable[..., Pretend], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(llm, "today", lambda: date(2026, 12, 3))
    settings = pilot(tmp_path, daily_token_limit=3000)
    pretend = api()
    llm.extract(settings, DOCUMENT)  # 120 + 80 + 2000 + 0 = 2200 tokens
    assert llm.tokens_today(settings) == 2200
    llm.extract(settings, DOCUMENT)  # 4400: past the ceiling after this one
    with pytest.raises(llm.SpendingLimit):
        llm.extract(settings, DOCUMENT)
    assert len(pretend.requests) == 2 and "daily token limit" in (llm.waiting_reason() or "")
    assert not llm.is_reachable(settings)
    monkeypatch.setattr(llm, "today", lambda: date(2026, 12, 4))
    llm.extract(settings, DOCUMENT)
    assert llm.tokens_today(settings) == 2200 and len(pretend.requests) == 3


def test_the_ceiling_survives_a_restart_and_a_damaged_count_reads_as_zero(
    tmp_path: Path, api: Callable[..., Pretend], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(llm, "today", lambda: date(2026, 12, 3))
    settings = pilot(tmp_path)
    api()
    llm.extract(settings, DOCUMENT)
    assert json.loads((settings.data_dir / "model-spend.json").read_text()) == {"day": "2026-12-03", "tokens": 2200}
    (settings.data_dir / "model-spend.json").write_text("not json")
    assert llm.tokens_today(settings) == 0


def test_reachable_means_a_key_and_room_under_the_ceiling_without_a_call(
    tmp_path: Path, api: Callable[..., Pretend], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.undo()  # conftest replaces is_reachable; this tests the real one
    import importlib

    real = importlib.reload(llm)
    assert real.is_reachable(pilot(tmp_path))
    assert not real.is_reachable(pilot(tmp_path / "other", key=None))


# ---- the settings


def test_anthropic_is_refused_in_the_local_profile() -> None:
    with pytest.raises(ConfigError, match="local profile uses Ollama only"):
        Settings(provider="anthropic", approved_providers=("anthropic",), model=MODEL, effort="low",
                 daily_token_limit=1000)  # fmt: skip


def test_anthropic_needs_a_claude_model_an_effort_and_a_ceiling(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not a Claude model"):
        pilot(tmp_path, model="qwen2.5:14b-instruct")
    with pytest.raises(ConfigError, match="EFFORT"):
        pilot(tmp_path, effort=None)
    with pytest.raises(ConfigError, match="EFFORT"):
        pilot(tmp_path, effort="extreme")
    for limit in (None, 0, -5):
        with pytest.raises(ConfigError, match="DAILY_TOKEN_LIMIT"):
            pilot(tmp_path, daily_token_limit=limit)
    for effort in EFFORTS:
        assert pilot(tmp_path, effort=effort).effort == effort


def test_anthropic_must_be_on_the_approved_list(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="approved list"):
        pilot(tmp_path, approved_providers=("ollama",))


def test_ollama_is_not_given_a_claude_model() -> None:
    with pytest.raises(ConfigError, match="not served by Ollama"):
        Settings(model=MODEL)


def test_the_settings_are_read_from_the_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    secrets = tmp_path / "secrets"
    secrets.mkdir()
    for name, value in {
        "PO_DASHBOARD_PROFILE": "pilot", "PO_DASHBOARD_HTTPS": "1", "PO_DASHBOARD_SECRETS_DIR": str(secrets),
        "PO_DASHBOARD_ALLOWED_HOSTS": "po.client.example", "PO_DASHBOARD_PROVIDER": "anthropic",
        "PO_DASHBOARD_APPROVED_PROVIDERS": "anthropic", "PO_DASHBOARD_MODEL": MODEL, "PO_DASHBOARD_EFFORT": "medium",
        "PO_DASHBOARD_DAILY_TOKEN_LIMIT": "2_000_000",
    }.items():  # fmt: skip
        monkeypatch.setenv(name, value)
    settings = Settings.from_env()
    assert (settings.provider, settings.model, settings.effort, settings.daily_token_limit) == (
        "anthropic", MODEL, "medium", 2_000_000)  # fmt: skip
    monkeypatch.setenv("PO_DASHBOARD_DAILY_TOKEN_LIMIT", "lots")
    with pytest.raises(ConfigError, match="whole number"):
        Settings.from_env()


def test_no_form_sent_to_claude_lists_choices_on_a_field_with_two_types() -> None:
    """DEF-071: Claude refuses `{"type": ["string", "null"], "enum": ["UPS", null]}` with a 400: every document on the
    pilot failed. The stand-in API accepts any form, so the shape itself is checked, for every form the app sends."""
    from po_dashboard.assistant import classify, rewrite
    from po_dashboard.extraction import party

    def refused(node: object) -> bool:
        if isinstance(node, dict):
            return (isinstance(node.get("type"), list) and "enum" in node) or any(refused(v) for v in node.values())
        return isinstance(node, list) and any(refused(v) for v in node)

    for form in (schema.EXTRACTION_SCHEMA, classify.SCHEMA, rewrite.SCHEMA, party.SCHEMA):
        assert not refused(llm.strict_schema(form))
    carrier = llm.strict_schema(schema.EXTRACTION_SCHEMA)["properties"]["carrier"]
    assert carrier == {"anyOf": [{"type": "string", "enum": list(schema.CARRIERS)}, {"type": "null"}]}
    assert schema.EXTRACTION_SCHEMA["properties"]["carrier"]["type"] == ["string", "null"]  # Ollama's is unchanged
