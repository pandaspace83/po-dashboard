"""The only module that calls a model (DEC-01, DEC-98, ARCHITECTURE §18.6): a reachability check, the extraction call
and the assistant's calls. Two providers sit behind it: Ollama on this machine (Settings refuses any other address) and,
once the client approves it in writing, Anthropic. The provider is the one in settings; nothing here switches to another
provider or model on its own (DEC-98 (3)). No document text goes in an error message or a log line."""

from __future__ import annotations

import copy
import json
import os
import random
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

import httpx

from po_dashboard.config import Settings
from po_dashboard.extraction import party, prompts, schema
from po_dashboard.secrets_store import SecretsError, open_secrets

# The first call after Ollama loads a 14b model can take minutes (CLAUDE.md).
EXTRACT_TIMEOUT = 600.0
# A dead server fails in seconds; only the wait for an answer is long.
CONNECT_TIMEOUT = 5.0
CONTEXT_TOKENS = 8192
MAX_REPLY_TOKENS = 2048  # a runaway reply stops here instead of running for minutes


class ModelError(RuntimeError):
    """The model server did not give a usable answer. The message holds no document text."""


class BadAnswer(ModelError):
    """The server answered, but the reply cannot be used (not the schema, or cut off at the reply limit). At temperature
    0 the same text gives the same reply, so trying again would fail the same way: the extractor does not (DEC-54)."""


class ModelBusy(ModelError):
    """A question was turned away because MAX_WAITING_QUESTIONS others already wait for the model (DEC-68)."""


class ModelUnavailable(ModelError):
    """The model server could not be reached at all (not running, or still starting). The document is not at fault:
    the scanner leaves it waiting and tries again next time, instead of marking it failed."""


class SpendingLimit(ModelUnavailable):
    """The day's token ceiling is reached (§18.6). Documents wait for the next day; the banner says so."""


@dataclass(frozen=True)
class CallRecord:
    """What is kept about each model call (DEC-98 (4), §18.6): never prompt or reply text."""

    provider: str = "ollama"
    model: str | None = None
    prompt_tokens: int | None = None  # the provider's own count of the uncached prompt
    reply_tokens: int | None = None  # the provider's own count of the reply (with any thinking)
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None
    retries: int = 0
    request_id: str | None = None
    stop_reason: str | None = None


@dataclass(frozen=True)
class Extraction:
    answer: dict[str, Any]
    seconds: float
    raw: str
    prompt_tokens: int | None = None  # Ollama's own count of the prompt, to tell when the window was reached
    reply_tokens: int | None = None  # Ollama's own count of the reply
    call: CallRecord = CallRecord()

    def record(self) -> dict[str, Any]:
        """The call's record as plain fields, for an extraction row or the assistant's trace."""
        return asdict(self.call) | {"prompt_tokens": self.prompt_tokens, "reply_tokens": self.reply_tokens}


MAX_WAITING_QUESTIONS = 3  # DEC-68: a fourth question is told the assistant is busy
CHAT_TIMEOUT = 600.0

Kind = Literal["document", "question"]


class _Gate:
    """One model call at a time across the app (DEC-68). A question takes the next turn ahead of every waiting document;
    a call already running is never interrupted. Questions go in the order they came. At most MAX_WAITING_QUESTIONS
    questions wait; a further one is refused at once with `ModelBusy`."""

    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._running = False
        self._questions: deque[object] = deque()
        self._documents = 0

    @contextmanager
    def turn(self, kind: Kind) -> Iterator[None]:
        me = object()
        with self._cond:
            if kind == "question":
                if len(self._questions) >= MAX_WAITING_QUESTIONS:
                    raise ModelBusy("the assistant is busy: other questions are already waiting")
                self._questions.append(me)
                self._cond.wait_for(lambda: not self._running and self._questions[0] is me)
                self._questions.popleft()
            else:
                self._documents += 1
                self._cond.wait_for(lambda: not self._running and not self._questions)
                self._documents -= 1
            self._running = True
        try:
            yield
        finally:
            with self._cond:
                self._running = False
                self._cond.notify_all()

    def waiting(self) -> tuple[int, int]:
        """(questions, documents) waiting now. For the health strip and tests."""
        with self._cond:
            return len(self._questions), self._documents


gate = _Gate()


@dataclass(frozen=True)
class _Call:
    system: str
    user: str
    json_schema: dict[str, Any]
    model: str
    max_reply_tokens: int
    timeout: float
    seed: int
    keep_alive: str


@dataclass(frozen=True)
class _Reply:
    raw: str
    seconds: float
    cut_off: bool
    prompt_tokens: int | None
    reply_tokens: int | None
    call: CallRecord = CallRecord()


def _count(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _chat(settings: Settings, call: _Call, kind: Kind) -> _Reply:
    """The one call to the provider in settings, taken in turn. The seconds are the call's, not the wait for the turn.
    Every error message is free of prompt and reply text."""
    with gate.turn(kind):
        if settings.provider == "anthropic":
            return _anthropic(settings, call)
        return _ollama(settings, call)


def _ollama(settings: Settings, call: _Call) -> _Reply:
    body = {
        "model": call.model,
        "stream": False,
        "format": call.json_schema,
        "keep_alive": call.keep_alive,
        "options": {
            "temperature": 0,
            "seed": call.seed,
            "num_ctx": CONTEXT_TOKENS,
            "num_predict": call.max_reply_tokens,
        },
        "messages": [{"role": "system", "content": call.system}, {"role": "user", "content": call.user}],
    }
    started = time.monotonic()
    try:
        wait = httpx.Timeout(call.timeout, connect=CONNECT_TIMEOUT)
        response = httpx.post(f"{settings.ollama_url}/api/chat", json=body, timeout=wait)
        response.raise_for_status()
        reply = response.json()
        raw = reply["message"]["content"]
        cut_off = reply.get("done_reason") == "length"
        prompt_tokens, reply_tokens = _count(reply.get("prompt_eval_count")), _count(reply.get("eval_count"))
    except (httpx.ConnectError, httpx.ConnectTimeout) as problem:
        raise ModelUnavailable("the model server is not reachable") from problem
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as problem:
        raise ModelError(f"the model server gave no answer ({type(problem).__name__})") from problem
    seconds = time.monotonic() - started
    record = CallRecord("ollama", call.model, prompt_tokens, reply_tokens, stop_reason=reply.get("done_reason"))
    return _Reply(raw, seconds, cut_off, prompt_tokens, reply_tokens, record)


def extract(
    settings: Settings,
    document_text: str,
    *,
    model: str | None = None,
    seed: int = 7,
    timeout: float = EXTRACT_TIMEOUT,
    keep_alive: str = "10m",
) -> Extraction:
    """Read one document's text with the extraction prompt and schema v1. On Ollama, temperature 0 and a fixed seed, so
    the same text gives the same answer. The text is fenced as data (DEC-09). Waits behind any question (DEC-68)."""
    call = _Call(prompts.SYSTEM, prompts.fence(document_text), schema.EXTRACTION_SCHEMA, model or settings.model,
                 MAX_REPLY_TOKENS, timeout, seed, keep_alive)  # fmt: skip
    got = _chat(settings, call, "document")
    if got.cut_off:
        raise BadAnswer("the reply was cut off at the reply limit")
    try:
        answer = schema.parse_answer(got.raw)
    except schema.NotAnAnswer as problem:
        raise BadAnswer(str(problem)) from problem
    return Extraction(answer=answer, seconds=got.seconds, raw=got.raw, prompt_tokens=got.prompt_tokens,
                      reply_tokens=got.reply_tokens, call=got.call)  # fmt: skip


def chat_json(
    settings: Settings,
    *,
    system: str,
    user: str,
    json_schema: dict[str, Any],
    model: str | None = None,
    seed: int = 7,
    max_reply_tokens: int = 512,
    timeout: float = CHAT_TIMEOUT,
    keep_alive: str = "10m",
) -> Extraction:
    """A question's model call, for any schema (DEC-68): the reply is a JSON object, constrained by `json_schema` at
    the server, and returned as a dict for the caller's own contract to check. Takes the next turn ahead of waiting
    documents; raises `ModelBusy` at once when 3 questions already wait. The caller fences any record text it puts in
    `user` (DEC-09). On Ollama, temperature 0 and a fixed seed."""
    call = _Call(system, user, json_schema, model or settings.model, max_reply_tokens, timeout, seed, keep_alive)
    got = _chat(settings, call, "question")
    if got.cut_off:
        raise BadAnswer("the reply was cut off at the reply limit")
    try:
        answer = json.loads(got.raw)
    except ValueError as problem:
        raise BadAnswer("the reply is not JSON") from problem
    if not isinstance(answer, dict):
        raise BadAnswer("the reply is not a JSON object")
    return Extraction(answer=answer, seconds=got.seconds, raw=got.raw, prompt_tokens=got.prompt_tokens,
                      reply_tokens=got.reply_tokens, call=got.call)  # fmt: skip


def read_party(settings: Settings, document_text: str, *, model: str | None = None) -> dict[str, Any]:
    """Who one of the company's own POs is from and to (DEC-115): a second, small question, asked only for a document
    just read as a purchase order. The caller checks every value against the document."""
    call = _Call(party.SYSTEM, prompts.fence(document_text), party.SCHEMA, model or settings.model, 512,
                 EXTRACT_TIMEOUT, 7, "10m")  # fmt: skip
    got = _chat(settings, call, "document")
    if got.cut_off:
        raise BadAnswer("the reply was cut off at the reply limit")
    try:
        answer = json.loads(got.raw)
    except ValueError as problem:
        raise BadAnswer("the reply is not JSON") from problem
    if not isinstance(answer, dict):
        raise BadAnswer("the reply is not a JSON object")
    return answer


def unload(settings: Settings, model: str) -> None:
    """Ask the server to free the model's memory. Best effort; nothing to free at a hosted provider."""
    if settings.provider != "ollama":
        return
    try:
        free = {"model": model, "messages": [], "keep_alive": 0}
        httpx.post(f"{settings.ollama_url}/api/chat", json=free, timeout=httpx.Timeout(60, connect=CONNECT_TIMEOUT))
    except httpx.HTTPError:
        pass


def is_reachable(settings: Settings, timeout: float = 1.0) -> bool:
    """True if Ollama answers on this machine and has the configured model. For Anthropic, true if its key is in the
    secrets store and the day's ceiling is not reached: no call is made, so the health strip costs nothing. Sends no
    document text."""
    if settings.provider == "anthropic":
        try:
            return bool(open_secrets(settings).get(ANTHROPIC_KEY)) and not _over_ceiling(settings)
        except SecretsError:
            return False
    try:
        response = httpx.get(f"{settings.ollama_url}/api/tags", timeout=timeout)
        response.raise_for_status()
        models = response.json().get("models", [])
    except (httpx.HTTPError, ValueError, AttributeError):
        return False
    return any(isinstance(m, dict) and m.get("name") == settings.model for m in models)


# ---------------------------------------------------------------- Anthropic (DEC-98, ARCHITECTURE §18.6)

ANTHROPIC_URL = "https://api.anthropic.com"  # fixed here, so an environment variable cannot send the call elsewhere
ANTHROPIC_KEY = "anthropic-api-key"  # the secret's name in the secrets store (§18.4)
# Room for the thinking current Claude models always do, and the answer. Only what is used is billed.
ANTHROPIC_REPLY_TOKENS = 16000
ANTHROPIC_RETRIES = 3  # 429, 529 and 5xx only, counted and recorded (§18.6)
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504, 529})
BASE_DELAY, MAX_DELAY, MAX_RETRY_AFTER = 2.0, 30.0, 60.0

# Seams for the tests: the HTTP client the SDK uses, the wait between retries and today's date.
http_client: Any = None
sleep: Callable[[float], None] = time.sleep
today: Callable[[], date] = date.today

_waiting: str | None = None  # why documents wait on the provider, for the banner; None when the last call worked
_spend_lock = threading.Lock()


def waiting_reason() -> str | None:
    """Why the provider is not reading now (unreachable after retries, key refused, or the day's ceiling), else None."""
    return _waiting


def _set_waiting(reason: str) -> str:
    global _waiting
    _waiting = reason
    return reason


def _unavailable(reason: str) -> ModelUnavailable:
    return ModelUnavailable(_set_waiting(reason))


def strict_schema(json_schema: dict[str, Any]) -> dict[str, Any]:
    """The same schema for the API's structured output, which needs every object closed (`additionalProperties`
    false), and which refuses a list of choices on a field with two types ("UPS" or null, DEF-071): each type becomes
    its own alternative, meaning the same. A copy: the schema Ollama is given does not change."""
    closed = copy.deepcopy(json_schema)

    def close(node: object) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object" or "properties" in node:
                node.setdefault("additionalProperties", False)
            if isinstance(node.get("type"), list) and "enum" in node:
                choices, types = node.pop("enum"), node.pop("type")
                node["anyOf"] = [
                    {"type": "null"} if one == "null" else {"type": one, "enum": [c for c in choices if c is not None]}
                    for one in types
                ]
            for value in node.values():
                close(value)
        elif isinstance(node, list):
            for value in node:
                close(value)

    close(closed)
    return closed


def _anthropic(settings: Settings, call: _Call) -> _Reply:
    import anthropic

    global _waiting
    if not call.model.startswith("claude-"):  # a row queued for the local model is not read by another one (DEC-98 (3))
        raise ModelError("this reading was queued for a model the AI provider does not serve")
    if _over_ceiling(settings):
        raise SpendingLimit(_set_waiting("the AI provider's daily token limit is reached; reading resumes tomorrow"))
    try:
        key = open_secrets(settings).get(ANTHROPIC_KEY)
    except SecretsError:
        key = None
    if not key:
        raise _unavailable("the AI provider's key is not in the secrets store")
    client = anthropic.Anthropic(
        api_key=key, base_url=ANTHROPIC_URL, max_retries=0, open_telemetry=False, http_client=http_client,
        timeout=anthropic.Timeout(call.timeout, connect=CONNECT_TIMEOUT),
    )  # fmt: skip
    request: dict[str, Any] = {
        "model": call.model,
        "max_tokens": ANTHROPIC_REPLY_TOKENS,
        # the fixed instructions come first and are cached, so each call pays mostly for its own text (§18.6)
        "system": [{"type": "text", "text": call.system, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": call.user}],
        "output_config": {"effort": settings.effort,
                          "format": {"type": "json_schema", "schema": strict_schema(call.json_schema)}},
    }  # fmt: skip
    started, retries = time.monotonic(), 0
    while True:
        retry_after: str | None = None
        try:
            message = client.messages.create(**request)
            break
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            raise _unavailable("the AI provider refused the app's key") from None
        except anthropic.APIStatusError as problem:
            if problem.status_code not in RETRY_STATUSES:
                raise ModelError(f"the AI provider refused the request (status {problem.status_code})") from None
            retry_after = problem.response.headers.get("retry-after")
        except anthropic.APIConnectionError:  # includes a timeout
            pass
        except anthropic.APIError as problem:
            raise ModelError(f"the AI provider gave no usable answer ({type(problem).__name__})") from None
        if retries == ANTHROPIC_RETRIES:
            raise _unavailable("the AI provider is busy or not answering") from None
        sleep(_delay(retries, retry_after))
        retries += 1
    seconds = time.monotonic() - started
    usage = message.usage
    read, written = _count(usage.cache_read_input_tokens), _count(usage.cache_creation_input_tokens)
    prompt_tokens, reply_tokens = _count(usage.input_tokens), _count(usage.output_tokens)
    _add_spend(settings, sum(n or 0 for n in (prompt_tokens, reply_tokens, read, written)))
    _waiting = None
    record = CallRecord("anthropic", str(message.model), prompt_tokens, reply_tokens, read, written, retries,
                        str(message._request_id or "")[:100] or None, message.stop_reason)  # fmt: skip
    if message.stop_reason == "refusal":  # a person reads it instead; no other model is tried (DEC-98 (3))
        raise BadAnswer("the AI provider declined to read it")
    raw = next((block.text for block in message.content if block.type == "text"), "")
    return _Reply(raw, seconds, message.stop_reason == "max_tokens", prompt_tokens, reply_tokens, record)


def _delay(retries: int, retry_after: str | None) -> float:
    if retry_after and retry_after.strip().isdigit():
        return min(float(retry_after), MAX_RETRY_AFTER)
    return min(MAX_DELAY, BASE_DELAY * float(2**retries)) * (0.5 + random.random() / 2)  # noqa: S311 - jitter


# ---------------------------------------------------------------- the daily token ceiling (§18.6)


def _spend_file(settings: Settings) -> Path:
    return settings.data_dir / "model-spend.json"


def tokens_today(settings: Settings) -> int:
    """Tokens billed today (input, output, cache read and cache write), from a small file in the data folder, so a
    restart does not reset the count."""
    try:
        saved = json.loads(_spend_file(settings).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    if not isinstance(saved, dict) or saved.get("day") != today().isoformat():
        return 0
    return _count(saved.get("tokens")) or 0


def _over_ceiling(settings: Settings) -> bool:
    return settings.daily_token_limit is not None and tokens_today(settings) >= settings.daily_token_limit


def _add_spend(settings: Settings, tokens: int) -> None:
    with _spend_lock:
        path = _spend_file(settings)
        total = tokens_today(settings) + tokens
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")
        part.write_text(json.dumps({"day": today().isoformat(), "tokens": total}), encoding="utf-8")
        os.replace(part, path)
