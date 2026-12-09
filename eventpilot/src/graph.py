"""The LangGraph: nodes, routing, the self-healing budget loop and the human gate."""
from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from . import agents
from .config import settings
from .state import PlanState


def _terminal(status: str, message_fn):
    def node(state: dict) -> dict:
        msg = message_fn(state)
        return {"status": status, "final_message": msg, "log": [f"[{status}] {msg}"]}
    return node


def human_approval(state: dict) -> dict:
    """Pause the whole graph until a person approves or declines."""
    ans = interrupt({"plan": state["plan"], "compliance": state["compliance"],
                     "question": "Approve this plan?"})
    return {"human_decision": str(ans), "log": [f"[human] {ans}"]}


def route_after_intake(s): return "venue" if s.get("status") != "refused" else END
def route_after_venue(s): return "planner" if s.get("status") != "rejected" else END


def route_after_compliance(s):
    c = s["compliance"]
    if c["optimizable"] and not s.get("optimizer_stuck") and s.get("optimizer_attempts", 0) < settings.OPTIMIZER_MAX_ATTEMPTS:
        return "optimizer"
    return {"approve_auto": "finalize", "needs_human": "human_approval", "reject": "reject"}[c["decision"]]


def route_after_optimizer(s): return "compliance" if s.get("optimizer_stuck") else "planner"
def route_after_human(s): return "finalize" if s["human_decision"].startswith("approve") else "declined"


def build_graph(checkpointer=None):
    g = StateGraph(PlanState)
    for name, fn in [("intake", agents.intake), ("venue", agents.venue), ("planner", agents.planner),
                     ("insights", agents.insights), ("compliance", agents.compliance),
                     ("optimizer", agents.optimizer), ("human_approval", human_approval)]:
        g.add_node(name, fn)
    g.add_node("reject", _terminal("rejected", lambda s: "This plan can't go ahead: " + s["compliance"]["rationale"]))
    g.add_node("declined", _terminal("declined", lambda s: "You declined the plan. Nothing was booked."))
    g.add_node("finalize", _terminal("booked", lambda s: "Plan approved and booked."))

    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", route_after_intake, {"venue": "venue", END: END})
    g.add_conditional_edges("venue", route_after_venue, {"planner": "planner", END: END})
    g.add_edge("planner", "insights")
    g.add_edge("insights", "compliance")
    g.add_conditional_edges("compliance", route_after_compliance, {
        "optimizer": "optimizer", "finalize": "finalize", "human_approval": "human_approval", "reject": "reject"})
    g.add_conditional_edges("optimizer", route_after_optimizer, {"planner": "planner", "compliance": "compliance"})
    g.add_conditional_edges("human_approval", route_after_human, {"finalize": "finalize", "declined": "declined"})
    for t in ("reject", "declined", "finalize"):
        g.add_edge(t, END)
    return g.compile(checkpointer=checkpointer or MemorySaver())
