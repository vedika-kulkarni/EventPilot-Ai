import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import llm, runner, tools  # noqa: E402
from src.schemas import EventRequirements, Selection, Timeline  # noqa: E402


class FakeLLM:
    """Stands in for the model: intake returns whatever the test sets; the rest are canned."""

    def __init__(self):
        self.req = {}
        self.calls = []

    def __call__(self, schema, messages, agent):
        self.calls.append(agent)
        if schema is EventRequirements:
            return EventRequirements(**self.req)
        if schema is Selection:
            return Selection(picks=[])  # empty -> the venue agent falls back to top-ranked
        if schema is Timeline:
            return Timeline(timeline=[{"time": "18:00", "activity": "Guests arrive"}], summary="A lovely evening.")
        raise AssertionError(schema)


@pytest.fixture
def fake(monkeypatch):
    f = FakeLLM()
    monkeypatch.setattr(llm, "structured", f)
    monkeypatch.setattr(tools, "today", lambda: date(2026, 12, 9))
    monkeypatch.setattr(runner, "_graph", None)  # fresh in-memory checkpointer per test
    return f


def req(**kw):
    base = dict(in_scope=True, event_type="birthday", city="Delhi", setting="any", guest_count=40,
                budget_inr=300000, event_date="2027-02-14", diet="any", extras=[])
    base.update(kw)
    return base
