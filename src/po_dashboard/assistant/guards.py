"""Keeping LangChain's cloud clients off (DEC-65, RISK-20).

`langgraph` brings `langsmith`, a client for LangChain's hosted tracing service that would send prompts, which hold
business data, outside this Mac if an environment variable turned it on. The assistant refuses to start when one of
those variables is set, and switches tracing off in its own process as well.
"""

from __future__ import annotations

import os
from collections.abc import MutableMapping

FLAGS = ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGSMITH_TRACING_V2", "LANGCHAIN_TRACING")
SETTINGS = ("LANGSMITH_API_KEY", "LANGCHAIN_API_KEY", "LANGSMITH_ENDPOINT", "LANGCHAIN_ENDPOINT")
_OFF = ("", "false", "0", "no", "off")


class TracingEnabled(RuntimeError):
    """A variable that would send the assistant's prompts to a cloud service is set."""


def refuse_tracing(environ: MutableMapping[str, str] | None = None) -> None:
    """Raise `TracingEnabled` if a tracing switch is on or a LangSmith key or endpoint is set; else switch tracing off.
    Only the variables' names are ever reported, never their values."""
    env = os.environ if environ is None else environ
    found = [n for n in FLAGS if env.get(n, "").strip().lower() not in _OFF]
    found += [n for n in SETTINGS if env.get(n, "").strip()]
    if found:
        raise TracingEnabled(
            f"The assistant will not start while {', '.join(found)} is set: it would send questions and records to "
            "LangChain's cloud service. Unset it and try again."
        )
    for name in ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2"):
        env[name] = "false"
