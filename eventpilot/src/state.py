"""Shared graph state: one dict that flows through every node."""
from __future__ import annotations

import operator
from typing import Annotated, List, Optional

from typing_extensions import TypedDict


class PlanState(TypedDict, total=False):
    user_request: str
    requirements: Optional[dict]
    candidates: Optional[dict]        # category -> ranked vendor ids the venue agent saw
    shortlist: Optional[dict]         # category -> {id, name, price_inr, price_unit, reason}
    plan: Optional[dict]              # timeline, budget lines, total, summary
    insights: Optional[dict]          # weather, checklist, packages, health
    compliance: Optional[dict]
    optimizer_attempts: int
    optimizer_stuck: bool
    optimization_log: Annotated[List[str], operator.add]
    human_decision: Optional[str]
    status: str                       # running|refused|rejected|needs_approval|booked|declined
    final_message: str
    log: Annotated[List[str], operator.add]
