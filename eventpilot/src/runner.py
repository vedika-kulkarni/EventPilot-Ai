"""Run the graph, stream step updates, and resume after the human decision."""
from __future__ import annotations

import uuid
from typing import Iterator

from langgraph.types import Command

from .graph import build_graph

_graph = None


def graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def new_thread() -> str:
    return uuid.uuid4().hex[:12]


def _cfg(thread: str) -> dict:
    return {"configurable": {"thread_id": thread}, "recursion_limit": 40}


def snapshot(thread: str) -> dict:
    """Current state as a plain dict plus whether we're waiting on a person."""
    st = graph().get_state(_cfg(thread))
    values = dict(st.values)
    if st.next:
        values["status"] = "needs_approval"
    return values


def stream(request: str | None, thread: str, resume: str | None = None) -> Iterator[dict]:
    """Yield {'node': name, 'log': [...]} per step; the last item is {'done': snapshot}."""
    inp = Command(resume=resume) if resume is not None else {"user_request": request, "status": "running",
                                                              "optimizer_attempts": 0}
    for chunk in graph().stream(inp, _cfg(thread), stream_mode="updates"):
        for node, upd in chunk.items():
            if node == "__interrupt__":
                yield {"node": "human_approval", "log": ["[human] waiting for approval"]}
            elif isinstance(upd, dict):
                yield {"node": node, "log": upd.get("log", [])}
    yield {"done": snapshot(thread)}


def run(request: str, thread: str | None = None) -> dict:
    thread = thread or new_thread()
    for ev in stream(request, thread):
        last = ev
    return {"thread": thread, **last["done"]}


def decide(thread: str, decision: str) -> dict:
    for ev in stream(None, thread, resume=decision):
        last = ev
    return {"thread": thread, **last["done"]}
