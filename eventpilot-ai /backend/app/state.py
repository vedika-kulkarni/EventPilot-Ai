import operator
from typing import Annotated, TypedDict


class PlanState(TypedDict, total=False):
    request: dict                      # original EventRequest
    categories: list[str]              # vendor categories to source
    pending_agents: list[str]          # remaining discovery agents (conditional routing)
    candidates: dict[str, list[dict]]  # RAG results per category
    selection: dict[str, dict]         # chosen vendor per category
    excluded: list[str]                # vendor ids the human rejected
    budget: float
    total_cost: float
    within_budget: bool
    proposal: dict                     # what the human reviews
    decision: str                      # approve | revise | reject
    revision: int
    final_plan: dict
    status: str
    trace: Annotated[list[dict], operator.add]   # agent activity log
