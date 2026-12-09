"""LangGraph workflow.

planner -> (conditional) venue / catering / experience -> budget_optimizer
        -> human_approval --revise--> budget_optimizer   (iterative refinement loop)
                          --approve-> itinerary -> END
                          --reject--> END
"""
from langgraph.graph import END, START, StateGraph

from .agents.approval import human_approval
from .agents.budget import budget_optimizer
from .agents.catering import catering
from .agents.experience import experience
from .agents.itinerary import itinerary
from .agents.planner import planner
from .agents.venue import venue
from .state import PlanState


def route_next(state: PlanState) -> str:
    pending = state.get("pending_agents") or []
    return pending[0] if pending else "budget_optimizer"


def route_decision(state: PlanState) -> str:
    return {"approve": "itinerary", "revise": "budget_optimizer"}.get(state.get("decision"), END)


def build_graph(checkpointer):
    g = StateGraph(PlanState)
    for name, fn in [("planner", planner), ("venue", venue), ("catering", catering), ("experience", experience),
                     ("budget_optimizer", budget_optimizer), ("human_approval", human_approval), ("itinerary", itinerary)]:
        g.add_node(name, fn)

    g.add_edge(START, "planner")
    targets = {n: n for n in ["venue", "catering", "experience", "budget_optimizer"]}
    for src in ["planner", "venue", "catering", "experience"]:
        g.add_conditional_edges(src, route_next, targets)
    g.add_edge("budget_optimizer", "human_approval")
    g.add_conditional_edges("human_approval", route_decision,
                            {"itinerary": "itinerary", "budget_optimizer": "budget_optimizer", END: END})
    g.add_edge("itinerary", END)
    return g.compile(checkpointer=checkpointer)
