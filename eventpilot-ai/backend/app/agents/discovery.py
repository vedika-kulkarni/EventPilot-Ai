"""Shared logic for the three RAG-powered discovery agents."""
from ..rag.retriever import get_retriever
from . import log
from .planner import CAT_TO_AGENT


def make_discovery_agent(agent_name: str):
    def node(state: dict) -> dict:
        req = state["request"]
        retriever = get_retriever()
        candidates = dict(state.get("candidates", {}))
        notes = []
        for cat in [c for c in state["categories"] if CAT_TO_AGENT[c] == agent_name]:
            query = f'{cat} {req["event_type"]} {req.get("preferences", "")}'
            found = retriever.search(cat, query, req["city"], req["guests"], k=5)
            candidates[cat] = found
            notes.append(f"{cat}: {len(found)} candidates" + (f" (best: {found[0]['name']})" if found else " - NONE FOUND"))
        return {
            "candidates": candidates,
            "pending_agents": state["pending_agents"][1:],
            "trace": log(agent_name, "Retrieved " + "; ".join(notes)),
        }

    return node
