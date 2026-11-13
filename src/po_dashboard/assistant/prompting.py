"""How the assistant's prompts are stored and how a person's words are put in one (ARCHITECTURE §17.3; DEC-09).

A prompt is a Markdown file in `prompts/` whose first line is `version: n`, so a trace can say which wording ran. The
person's question is fenced as data and never acts as an instruction.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

MARKERS = ("QUESTION", "RECORDS")
PROMPTS = Path(__file__).resolve().parent / "prompts"


def load(name: str) -> tuple[int, str]:
    """The version and the text of `prompts/<name>.md`."""
    first, _, text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8").partition("\n")
    label, _, number = first.partition(":")
    if label.strip() != "version" or not number.strip().isdigit():
        raise ValueError(f"{name}.md must start with 'version: n'")
    return int(number), text.strip()


def fence(words: str, label: str = "QUESTION") -> str:
    """Words between markers, as data. A marker inside them is made harmless so they cannot close their own fence."""
    safe = words
    for name in MARKERS:  # any fence's marker, so a record cannot close the question's fence either
        safe = safe.replace(f"<<<{name}", f"<<< {name}").replace(f"{name}>>>", f"{name} >>>")
    return f"<<<{label}\n{safe}\n{label}>>>"


def flat_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """A pydantic JSON schema with every `$ref` written in place and the titles dropped, for the model server's
    constrained decoding."""
    defs = schema.get("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                return walk(defs[node["$ref"].rsplit("/", 1)[1]])
            return {k: walk(v) for k, v in node.items() if k not in ("$defs", "title")}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    flat: dict[str, Any] = walk(schema)
    return flat
