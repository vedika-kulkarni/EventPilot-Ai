from typing import Literal, Optional
from pydantic import BaseModel, Field


class EventRequest(BaseModel):
    event_type: str = Field(..., examples=["wedding", "corporate", "birthday"])
    guests: int = Field(..., gt=0, le=2000)
    budget: float = Field(..., gt=0)
    city: str
    date: Optional[str] = None
    start_time: str = "18:00"
    preferences: str = ""
    services: list[str] = ["venue", "catering", "entertainment", "decor"]


class Decision(BaseModel):
    decision: Literal["approve", "revise", "reject"]
    new_budget: Optional[float] = Field(default=None, gt=0)
    excluded_vendor_ids: list[str] = []
