"""PD-9.15 (TC-AS-18): the catalog of fixed replies for everyday chat (DEC-79, ARCHITECTURE §17.10). Every phrase
reaches its own reply, matching is whole-sentence only, and no catalog reply reads a record or asks the model."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from po_dashboard.assistant import classify, replies
from po_dashboard.assistant.backend import SyntheticBackend
from po_dashboard.assistant.contracts import AnswerKind, Intent, Role
from po_dashboard.assistant.graph import Assistant

CATALOG = replies.catalog()


def test_the_catalog_has_the_approved_replies_each_with_text_and_a_group() -> None:
    assert len(CATALOG) == 46  # the 45 of ARCHITECTURE §17.10 and GREETING_AGAIN, which has no phrases of its own
    assert len({r.id for r in CATALOG}) == len(CATALOG)
    assert all(r.text.strip() and r.group for r in CATALOG)
    assert [r.id for r in CATALOG if not r.phrases] == [replies.GREETING_AGAIN]


def test_no_two_replies_share_a_phrase_and_every_phrase_is_already_normal() -> None:
    seen: dict[str, str] = {}
    for reply in CATALOG:
        for phrase in reply.phrases:
            key = replies.normalise(phrase)
            assert key == phrase, f"{phrase!r} is not written the way it is matched ({key!r})"
            assert key not in seen, f"{phrase!r} is in {reply.id} and {seen[key]}"
            seen[key] = reply.id


def test_each_phrase_reaches_its_own_reply() -> None:
    for reply in CATALOG:
        for phrase in reply.phrases:
            assert replies.match(phrase) is reply, phrase
            assert replies.reply_to([phrase.upper() + "!!!"], None) in (reply, replies.by_id(replies.GREETING_AGAIN))


@pytest.mark.parametrize(
    ("typed", "same_as"),
    [
        ("Hello!!!", "hello"), (" hi ", "hi"), ("HI", "hi"), ("What’s up?", "whats up"), ("whats   up", "whats up"),
        ("Thanks \U0001f44d", "thanks"), ("…thank you...", "thank you"), ("Ｈｅｌｌｏ", "hello"),
        ("What's Up", "whats up"),
    ],
)  # fmt: skip
def test_normalising_ignores_case_spaces_marks_emoji_curly_quotes_and_width(typed: str, same_as: str) -> None:
    assert replies.match(typed) is replies.match(same_as) and replies.match(same_as) is not None


@pytest.mark.parametrize(
    "words",
    [
        "Hello Acme Fasteners", "Thanks for that", "Hithere", "hello there how are you", "hi PO-1005",
        "ok what is the status",
        "Thank you, but the reconciliation is incorrect.", "Okay, now show me PO 4567.", "no po 5001", "yes show PO-1",
        "thank", "", "   ", "!!!", "the hello", "helloo",
    ],
)  # fmt: skip
def test_a_sentence_with_anything_more_than_a_phrase_matches_nothing(words: str) -> None:
    assert replies.match(words) is None


def test_commas_join_phrases_only_when_every_piece_is_a_phrase_and_the_last_reply_wins() -> None:
    assert replies.match("Hello, how are you?") is replies.by_id("HOW_ARE_YOU")
    assert replies.match("Thanks, bye!") is replies.by_id("GOODBYE")
    assert replies.match("Hey, good morning.") is replies.by_id("GOOD_MORNING")


def test_a_message_of_only_phrases_gets_the_last_ones_reply_and_a_real_question_beside_one_gets_none() -> None:
    assert replies.reply_to(classify.sentences("Hello. How are you? Thanks!")) is replies.by_id("THANKS")
    assert replies.reply_to(classify.sentences("Thanks! Why is PO-1005 late?")) is None
    assert replies.reply_to([]) is None


def test_a_greeting_right_after_a_greeting_gets_the_second_reply_and_nothing_else_does() -> None:
    assert replies.reply_to(["hello"], None) is replies.by_id("GREETING")
    assert replies.reply_to(["hello"], "GREETING") is replies.by_id(replies.GREETING_AGAIN)
    assert replies.reply_to(["hi"], replies.GREETING_AGAIN) is replies.by_id(replies.GREETING_AGAIN)
    assert replies.reply_to(["thanks"], "GREETING") is replies.by_id("THANKS")
    assert replies.reply_to(["hello"], "THANKS") is replies.by_id("GREETING")


def test_yes_and_no_each_have_one_reply_that_fits_after_any_question() -> None:
    assert replies.match("yes") is replies.by_id("YES") and replies.match("No") is replies.by_id("NO")
    for reply in CATALOG:  # no reply asks a yes/no question whose answer changes what happens next (owner, 11/23)
        assert not re.search(r"\b(?:would you like me|shall i|do you want me|should i)\b", reply.text, re.I), reply.id


def test_no_reply_names_a_page_the_app_does_not_have() -> None:
    nav = (Path(replies.__file__).parents[1] / "templates" / "base.html").read_text(encoding="utf-8")
    for reply in CATALOG:
        for page in re.findall(r"on the ([A-Z][a-z]+(?: [a-z]+)*) page", reply.text):
            assert re.search(rf'href="/[a-z-]+"[^>]*>[^<]*{re.escape(page)}', nav), (reply.id, page)
    assert any("Purchase orders page" in r.text for r in CATALOG)


def test_the_replies_state_nothing_from_records_and_say_what_the_assistant_really_does() -> None:
    text = Path(replies.CATALOG).read_text(encoding="utf-8")
    assert not re.search(r"\{\w*\}", text), "a reply is a fixed string: nothing is filled in"
    for reply in CATALOG:
        assert not re.search(r"\b(?:i have sent|i sent|i updated|i changed|i deleted|i approved)\b", reply.text, re.I)
        assert not re.search(r"\bPO[- ]?\d+\W+(?:is|has|was)\b", reply.text, re.I), reply.id  # no status of any PO
    capabilities = replies.by_id("CAPABILITIES").text
    assert "never change one or send an email" in capabilities
    assert Counter(r.group for r in CATALOG)["Opening"] == 11


# --- through the whole assistant: no records read and no model asked ---------------------------------------------


class Spy:
    """The model client: any call is a failure."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, *_a: Any, **_k: Any) -> Any:
        self.calls += 1
        raise AssertionError("a catalog reply must not ask the model")


class Reads(SyntheticBackend):
    """The synthetic records, counting every read of a record."""

    reads = 0

    def __getattribute__(self, name: str) -> Any:
        if name in ("po_status", "open_items", "customer_orders", "exceptions", "uploads", "alerts", "names"):
            Reads.reads += 1
        return object.__getattribute__(self, name)


def test_every_catalog_phrase_is_answered_without_the_model_or_a_record() -> None:
    spy = Spy()
    bot = Assistant(Reads(SyntheticBackend.from_file()._data), chat=spy)  # noqa: SLF001
    for reply in CATALOG:
        for phrase in reply.phrases:
            answer = bot.ask(phrase, Role.BUYER, thread=f"t-{reply.id}")
            part = answer.parts[0]
            assert len(answer.parts) == 1 and part.kind is AnswerKind.CHAT and part.intent is Intent.CHAT, phrase
            assert part.reply_id in (reply.id, replies.GREETING_AGAIN) and part.text
            assert answer.sources == () and answer.trace.model_calls == (), phrase
            bot.forget(f"t-{reply.id}")
    assert spy.calls == 0 and Reads.reads == 0


def test_a_real_question_beside_chat_still_runs_and_the_chat_adds_no_part() -> None:
    bot = Assistant(Reads(SyntheticBackend.from_file()._data), chat=Spy())  # noqa: SLF001
    got = bot.ask("Thanks! Why is PO-1005 flagged?", Role.BUYER)
    assert [p.kind for p in got.parts] == [AnswerKind.ANSWER] and "3 days late" in got.text
    assert bot.ask("that's wrong", Role.BUYER, context=()).parts[0].reply_id == "NEGATIVE"


def test_hello_after_hello_is_the_second_greeting_when_the_page_passes_the_last_reply() -> None:
    bot = Assistant(Reads(SyntheticBackend.from_file()._data), chat=Spy())  # noqa: SLF001
    assert bot.ask("hello", Role.BUYER).parts[0].reply_id == "GREETING"
    assert bot.ask("hello", Role.BUYER, last_reply="GREETING").parts[0].reply_id == replies.GREETING_AGAIN
