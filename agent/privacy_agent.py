"""Agent 1 of 2: the Privacy agent. It decides which imported photos may be proposed.

  Privacy agent    sees the pictures; may record a privacy decision; cannot
                   write captions, propose, approve or publish.
  Portfolio agent  (agent/loop.py) writes captions and proposes; cannot see
                   pictures, change a decision, approve or publish.

Why two agents (the assignment asks for a reason): separation of privilege. A
trick that fools one of them does not give it the power of the other.

LangGraph:  START -> next_photo -> inspect_photo -> record_decision -> next_photo ... -> END

The model only reports what it sees; security/policy.py::decide_privacy decides.
The decision is stored with the photo (the agent's memory), so each photo is
looked at once. Any failure leaves the photo private.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from agent import observability
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from typing_extensions import TypedDict

from importers.vision import VisionError, inspect
from security import decide_privacy

MAX_PHOTOS = 10  # per run; the rest stay private until the next run
STOP_CODES = {"unreachable", "model_missing", "not_local"}  # trying the next photo would fail too


class PrivacyTools:
    """The only things this agent can do. It never gets the sandbox itself."""

    def __init__(self, sandbox):
        self.pending: Callable[[], list[str]] = sandbox.photos_to_review
        self.image_path: Callable[[str], Path] = sandbox.image_path
        self.record: Callable[[str, dict], None] = sandbox.apply_review


class PrivacyState(TypedDict, total=False):
    remaining: int
    reviewed: int
    stopped: bool


@dataclass
class PrivacyContext:
    tools: PrivacyTools
    inspect: Callable[[Path], Any]
    on_review: Callable[[dict], None] | None = None
    queue: list[str] = field(default_factory=list)
    decision: dict | None = None
    error: str | None = None


def next_photo(state: PrivacyState, runtime: Runtime[PrivacyContext]) -> dict:
    return {"remaining": len(runtime.context.queue)}


def inspect_photo(state: PrivacyState, runtime: Runtime[PrivacyContext]) -> dict:
    ctx = runtime.context
    ctx.decision = None
    pid = ctx.queue[0]
    with observability.span("inspect_photo", "tool"):
        try:
            ctx.decision = decide_privacy(ctx.inspect(ctx.tools.image_path(pid)).model_dump())
        except VisionError as exc:
            if exc.code in STOP_CODES:
                ctx.error = exc.message
            else:
                ctx.decision = decide_privacy(None)
        except Exception:  # damaged file, unexpected bug: the photo stays private
            ctx.decision = decide_privacy(None)
    return {"stopped": ctx.error is not None}


def record_decision(state: PrivacyState, runtime: Runtime[PrivacyContext]) -> dict:
    ctx = runtime.context
    pid = ctx.queue.pop(0)
    ctx.tools.record(pid, ctx.decision)
    if ctx.on_review:
        ctx.on_review({"photo_id": pid, "verdict": ctx.decision["verdict"], "reasons": ctx.decision["reasons"]})
    return {"reviewed": state.get("reviewed", 0) + 1}


def build_privacy_graph():
    g = StateGraph(PrivacyState, context_schema=PrivacyContext)
    for node in (next_photo, inspect_photo, record_decision):
        g.add_node(node.__name__, node)
    g.add_edge(START, "next_photo")
    g.add_conditional_edges("next_photo", lambda s: s["remaining"] > 0, {True: "inspect_photo", False: END})
    g.add_conditional_edges("inspect_photo", lambda s: s["stopped"], {True: END, False: "record_decision"})
    g.add_edge("record_decision", "next_photo")
    return g.compile(name="privacy_agent")


PRIVACY_GRAPH = build_privacy_graph()


class PrivacyAgent:
    def __init__(self, sandbox, inspect_fn: Callable[[Path], Any] | None = None):
        self.tools = PrivacyTools(sandbox)
        self._inspect = inspect_fn or inspect

    def review(self, on_review: Callable[[dict], None] | None = None) -> dict:
        """Review the photos that have no decision yet. Returns {"reviewed": n, "error": text or None}."""
        queue = self.tools.pending()[:MAX_PHOTOS]
        ctx = PrivacyContext(self.tools, self._inspect, on_review, queue)
        out = PRIVACY_GRAPH.invoke({"reviewed": 0}, context=ctx, config={"recursion_limit": 3 * MAX_PHOTOS + 3})
        return {"reviewed": out.get("reviewed", 0), "error": ctx.error}
