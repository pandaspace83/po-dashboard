"""The assistant's steps as a LangGraph `StateGraph` (ARCHITECTURE §17.2; DEC-64, DEC-65).

    reference check -> rewrite -> classify -> route -> read -> evidence check -> answer

Each step is plain code from `rewrite.py`, `classify.py`, `workflows.py` and `answers.py`; the graph only runs them in
order and keeps the conversation's context in memory (LangGraph's in-memory saver, never a file). The state holds
only JSON-safe values, so nothing the checkpointer stores needs a registered type. LangChain's cloud clients are kept
off by `guards.refuse_tracing`; no model client comes from LangChain: the two steps that may ask the model call
`models/llm.py` themselves.

An early stop (a question back, "one at a time", busy, no model) goes straight to the answer step with its text ready.
Nothing in this module writes to the records, and it holds no question or document text in its trace (DEC-13).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from po_dashboard.assistant import answers, classify, guards, replies, rewrite, workflows
from po_dashboard.assistant.backend import RecordsBackend
from po_dashboard.assistant.contracts import (
    Answer,
    AnswerKind,
    Confidence,
    Evidence,
    Intent,
    ModelCall,
    Part,
    PartAnswer,
    Reason,
    RewriteHow,
    Role,
    SourceKind,
    SourceRef,
    Step,
    StepRun,
    Trace,
    Turn,
    WorkflowRequest,
    WorkflowResult,
)
from po_dashboard.config import Settings
from po_dashboard.models import llm

MAX_CONTEXT = 10  # records remembered from earlier answers

ADMIN_ONLY = classify.ADMIN_ONLY  # what stays admin-only on the screens stays admin-only here (OPEN-30)

RUN, REFUSE, CLARIFY, SKIP = "run", "refuse", "clarify", "skip"
Chat = Callable[..., llm.Extraction]


class State(TypedDict, total=False):
    question: str
    role: str
    context: list[dict[str, Any]]  # the records earlier answers cited: the only thing kept between questions
    last_reply: str | None  # the catalog id of the conversation's last reply, if it was chat
    lean: bool
    rewrite: dict[str, Any] | None
    parts: list[dict[str, Any]]
    plan: list[str]
    results: list[dict[str, Any] | None]
    part_answers: list[dict[str, Any]]
    calls: list[dict[str, Any]]
    runs: list[dict[str, Any]]
    answer: dict[str, Any] | None


def _dump(model: Any) -> dict[str, Any]:
    return model.model_dump(mode="json")  # type: ignore[no-any-return]


def _context(state: State) -> tuple[SourceRef, ...]:
    return tuple(SourceRef.model_validate(s) for s in state.get("context", []))


def _calls(state: State, more: tuple[ModelCall, ...]) -> list[dict[str, Any]]:
    return [*state.get("calls", []), *(_dump(c) for c in more)]


def _early(answer: PartAnswer, **more: Any) -> dict[str, Any]:
    return {"part_answers": [_dump(answer)], **more}


def _which(candidates: tuple[SourceRef, ...]) -> str:
    names = [c.label for c in candidates]
    return "Which one do you mean: " + ", ".join(names[:-1]) + f" or {names[-1]}?"


def _drafts_after_asks(parts: list[Part]) -> list[Part]:
    """ "Why is PO-1005 late? Draft a note to the vendor.": a draft that names no record, after an ASK that named one,
    is about the ASK's records (DEC-66), so it is a DRAFT and not a question back. It uses that ASK's evidence."""
    out: list[Part] = []
    for part in parts:
        asks_which = part.intent is Intent.CLARIFY and part.missing == (classify.WHICH_RECORD,)
        if asks_which and any(p.intent is Intent.ASK and p.identifiers.named for p in out):
            part = Part(intent=Intent.DRAFT, words=part.words, identifiers=part.identifiers,
                        reasons=(Reason.DRAFT_WORDS,), confidence=Confidence.MEDIUM)  # fmt: skip
        out.append(part)
    return out


class AssistantGraph:
    """The compiled graph, over one records backend and one model call (a stub in tests)."""

    def __init__(
        self, backend: RecordsBackend, *, settings: Settings | None = None, chat: Chat = llm.chat_json
    ) -> None:
        guards.refuse_tracing()
        self.backend, self.settings, self.chat = backend, settings or Settings(), chat
        self.graph = self._build().compile(checkpointer=InMemorySaver())

    # --- the steps -------------------------------------------------------------------------------------------------

    def _start(self, state: State) -> dict[str, Any]:
        return {"lean": False, "rewrite": None, "parts": [], "plan": [], "results": [], "part_answers": [],
                "calls": [], "runs": [], "answer": None}  # fmt: skip

    def _catalog(self, state: State) -> dict[str, Any]:
        """Everyday chat first (PD-9.15): a message that is wholly catalog sentences gets the last one's fixed reply,
        before the reference check, which would send "that's wrong" to the rewrite step and the model."""
        reply = replies.reply_to(classify.sentences(state["question"]), state.get("last_reply"))
        if reply is None:
            return {}
        return _early(PartAnswer(intent=Intent.CHAT, kind=AnswerKind.CHAT, text=reply.text, reply_id=reply.id))

    def _reference_check(self, state: State) -> dict[str, Any]:
        return {"lean": bool(state.get("context")) and rewrite.refers_back(state["question"])}

    def _rewrite(self, state: State) -> dict[str, Any]:
        turn = Turn(question=state["question"], role=Role(state["role"]), context=_context(state))
        try:
            made, calls = rewrite.rewrite(turn, settings=self.settings, chat=self.chat)
        except llm.ModelBusy:
            return _early(answers.busy())
        except llm.ModelUnavailable:
            return _early(answers.unavailable())
        out: dict[str, Any] = {"rewrite": _dump(made), "calls": _calls(state, calls)}
        if made.how is RewriteHow.CLARIFY:
            out["part_answers"] = [_dump(PartAnswer(intent=Intent.CLARIFY, kind=AnswerKind.CLARIFY,
                                                     text=_which(made.candidates)))]  # fmt: skip
        return out

    def _classify(self, state: State) -> dict[str, Any]:
        made = state.get("rewrite")
        words = made["question"] if made else state["question"]
        try:
            found, calls = classify.classify(words, context=_context(state), settings=self.settings, chat=self.chat,
                                             names=self.backend.names())  # fmt: skip
        except llm.ModelBusy:
            return _early(answers.busy())
        except llm.ModelUnavailable:
            return _early(answers.unavailable())
        out: dict[str, Any] = {"parts": [_dump(p) for p in found.parts], "calls": _calls(state, calls)}
        if found.too_many_parts:
            out["part_answers"] = [_dump(answers.one_at_a_time())]
        return out

    def _route(self, state: State) -> dict[str, Any]:
        """Each part goes to the records, is refused in words, or is asked back. Any part needing a question back
        means the assistant asks first and runs nothing (DEC-66)."""
        parts = _drafts_after_asks([Part.model_validate(p) for p in state["parts"]])
        plan: list[str] = []
        for part in parts:
            if ADMIN_ONLY.search(part.words) or part.intent is Intent.UNSUPPORTED:
                plan.append(REFUSE)
            elif part.intent is Intent.CLARIFY:
                plan.append(CLARIFY)
            else:
                plan.append(RUN)
        if CLARIFY in plan:
            plan = [CLARIFY if p == CLARIFY else SKIP for p in plan]
        return {"plan": plan, "parts": [_dump(p) for p in parts]}

    def _read(self, state: State) -> dict[str, Any]:
        """The fixed read functions, one part at a time, in the person's order. A DRAFT that names no record uses the
        evidence of the ASK before it in the same question."""
        role = Role(state["role"])
        results: list[dict[str, Any] | None] = []
        earlier: Evidence | None = None
        for raw, action in zip(state["parts"], state["plan"], strict=True):
            part = Part.model_validate(raw)
            if action != RUN:
                results.append(None)
                continue
            intent = part.intent
            if not (intent is Intent.ASK or intent is Intent.SUMMARIZE or intent is Intent.DRAFT):
                results.append(None)  # a route that runs only the three that read records
                continue
            use = earlier if intent is Intent.DRAFT else None
            result = workflows.read(WorkflowRequest(intent=intent, part=part, role=role, earlier=use), self.backend)
            results.append(_dump(result))
            if part.intent is Intent.ASK:
                earlier = result.evidence
        return {"results": results}

    def _evidence_check(self, state: State) -> dict[str, Any]:
        """Nothing to change here: `answer_part` makes an answer only from a result that passes `answers.enough`, and
        words INSUFFICIENT for the rest. The step is kept apart so the trace shows it ran."""
        return {}

    def _answer(self, state: State) -> dict[str, Any]:
        started = time.perf_counter()
        role = Role(state["role"])
        parts_out = [PartAnswer.model_validate(p) for p in state.get("part_answers", [])]
        if not parts_out:
            results = state.get("results", [])
            for i, (raw, action) in enumerate(zip(state["parts"], state["plan"], strict=True)):
                result = results[i] if i < len(results) else None
                part = Part.model_validate(raw)
                if action == REFUSE:
                    parts_out.append(answers.refusal(part, role, admin_only=bool(ADMIN_ONLY.search(part.words))))
                elif action == CLARIFY:
                    parts_out.append(answers.clarification(part))
                elif action == RUN and result is not None:
                    parts_out.append(answers.answer_part(part, WorkflowResult.model_validate(result)))
        made = state.get("rewrite")
        runs = [*state.get("runs", []), {"step": Step.ANSWER.value, "seconds": round(time.perf_counter() - started, 4)}]
        trace = Trace(steps=tuple(StepRun.model_validate(r) for r in runs),
                      model_calls=tuple(ModelCall.model_validate(c) for c in state.get("calls", [])))  # fmt: skip
        answer = Answer(question=state["question"], question_used=made["question"] if made else state["question"],
                        parts=tuple(parts_out), trace=trace)  # fmt: skip
        # Only what this answer cited is remembered; an answer that cited nothing leaves the context as it was.
        context = [_dump(s) for s in next_context(answer, _context(state))]
        return {"answer": _dump(answer), "context": context, "runs": runs}

    # --- the wiring ------------------------------------------------------------------------------------------------

    def _timed(self, step: Step | None, fn: Callable[[State], dict[str, Any]]) -> Callable[[State], dict[str, Any]]:
        def node(state: State) -> dict[str, Any]:
            started = time.perf_counter()
            out = fn(state)
            if step is not None and step is not Step.ANSWER:
                runs = [
                    *state.get("runs", []),
                    {"step": step.value, "seconds": round(time.perf_counter() - started, 4)},
                ]
                out = {**out, "runs": runs}
            return out

        return node

    def _build(self) -> StateGraph:  # type: ignore[type-arg]
        g: StateGraph = StateGraph(State)  # type: ignore[type-arg]
        steps: list[tuple[str, Step | None, Callable[[State], dict[str, Any]]]] = [
            ("start", None, self._start),
            ("catalog", None, self._catalog),
            ("reference_check", Step.REFERENCE_CHECK, self._reference_check),
            ("rewrite", Step.REWRITE, self._rewrite),
            ("classify", Step.CLASSIFY, self._classify),
            ("route", Step.ROUTE, self._route),
            ("read", Step.READ, self._read),
            ("evidence_check", Step.EVIDENCE_CHECK, self._evidence_check),
            ("answer", Step.ANSWER, self._answer),
        ]
        for name, step, fn in steps:
            g.add_node(name, self._timed(step, fn), input_schema=State)  # type: ignore[call-overload]
        g.add_edge(START, "start")
        g.add_edge("start", "catalog")
        g.add_conditional_edges("catalog", lambda s: "answer" if s["part_answers"] else "reference_check")
        g.add_conditional_edges("reference_check", lambda s: "rewrite" if s["lean"] else "classify")
        g.add_conditional_edges("rewrite", lambda s: "answer" if s["part_answers"] else "classify")
        g.add_conditional_edges("classify", lambda s: "answer" if s["part_answers"] else "route")
        g.add_conditional_edges("route", lambda s: "read" if RUN in s["plan"] else "answer")
        g.add_edge("read", "evidence_check")
        g.add_edge("evidence_check", "answer")
        g.add_edge("answer", END)
        return g


def next_context(answer: Answer, previous: tuple[SourceRef, ...]) -> tuple[SourceRef, ...]:
    """The records the next question may refer back to: what this answer cited, or, when it cited nothing, what the
    conversation held before (DEC-67). An email link is never something "it" or "that PO" means, so it is not kept."""
    cited = tuple(s for s in answer.sources if s.kind is not SourceKind.EMAIL)[:MAX_CONTEXT]
    return cited or previous


class Assistant:
    """Ask the assistant a question. One conversation per `thread`, kept in memory for this process only; or, for the
    page, the conversation's records passed in each time with `context` and the thread forgotten after."""

    def __init__(
        self, backend: RecordsBackend, *, settings: Settings | None = None, chat: Chat = llm.chat_json
    ) -> None:
        self._graph = AssistantGraph(backend, settings=settings, chat=chat)

    def ask(
        self, question: str, role: Role = Role.BUYER, *, thread: str = "default",
        context: tuple[SourceRef, ...] | None = None, last_reply: str | None = None,
    ) -> Answer:  # fmt: skip
        try:
            Turn(question=question, role=role, context=context or ())
        except ValidationError as problem:
            raise ValueError("Ask a question of 1 to 1000 characters.") from problem
        given: dict[str, Any] = {"question": question, "role": role.value}
        if context is not None:
            given["context"] = [_dump(s) for s in context]
        if last_reply is not None:
            given["last_reply"] = last_reply
        out = self._graph.graph.invoke(given, {"configurable": {"thread_id": thread}})
        return Answer.model_validate(out["answer"])

    def forget(self, thread: str) -> None:
        """Drop everything the in-memory saver holds for a thread, so a long-running server does not grow."""
        saver = self._graph.graph.checkpointer
        if isinstance(saver, InMemorySaver):
            saver.delete_thread(thread)
