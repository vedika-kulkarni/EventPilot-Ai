"""Pydantic contracts the agents use to hand work to each other.

The LLM is forced to emit these (structured output), and every handoff is
stored in graph state as a plain dict so checkpoints stay JSON-safe.
"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

EventType = Literal["wedding", "corporate", "birthday", "anniversary", "conference", "party", "other"]
Category = Literal["venue", "caterer", "decorator", "entertainment", "photographer"]
EXTRAS = ["decorator", "entertainment", "photographer"]


class EventRequirements(BaseModel):
    """The user's plain-language request, as structured data."""

    in_scope: bool = Field(description="True only for a genuine event-planning request.")
    refusal_reason: Optional[str] = Field(default=None, description="Short, polite reason if out of scope.")
    event_type: EventType = "other"
    city: str = ""
    setting: Literal["indoor", "outdoor", "any"] = "any"
    guest_count: int = 0
    budget_inr: int = Field(default=0, description="Total budget in rupees. '8 lakh' = 800000.")
    event_date: str = Field(default="", description="Date as the user wrote it.")
    diet: Literal["veg", "non-veg", "veg-and-nonveg", "any"] = "any"
    cuisine: Optional[str] = None
    extras: List[Literal["decorator", "entertainment", "photographer"]] = Field(
        default_factory=list, description="Extra services the user asked for."
    )
    vibe: Optional[str] = Field(default=None, description="Free-text style or special requests.")


class Pick(BaseModel):
    category: Category
    id: str = Field(description="Vendor id, chosen ONLY from the candidates provided.")
    reason: str


class Selection(BaseModel):
    picks: List[Pick]
    notes: str = ""


class ScheduleItem(BaseModel):
    time: str
    activity: str


class Timeline(BaseModel):
    timeline: List[ScheduleItem]
    summary: str = Field(description="One short paragraph describing the event in plain language.")
