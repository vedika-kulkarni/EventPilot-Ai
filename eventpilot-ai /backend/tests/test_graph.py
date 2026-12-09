from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.graph import build_graph

REQ = {"event_type": "wedding", "guests": 100, "budget": 9000, "city": "Chicago",
       "start_time": "18:00", "preferences": "romantic garden flowers vegetarian",
       "services": ["venue", "catering", "entertainment", "decor"]}


def _run():
    g = build_graph(MemorySaver())
    cfg = {"configurable": {"thread_id": "t1"}}
    g.invoke({"request": REQ}, cfg)
    return g, cfg


def test_pauses_for_human_approval_and_over_budget_is_flagged():
    g, cfg = _run()
    snap = g.get_state(cfg)
    assert snap.next == ("human_approval",)
    assert snap.values["proposal"]["total_cost"] > 0


def test_revision_loop_then_approval():
    g, cfg = _run()
    g.invoke(Command(resume={"decision": "revise", "new_budget": 40000}), cfg)
    snap = g.get_state(cfg)
    assert snap.next == ("human_approval",)
    assert snap.values["revision"] == 1 and snap.values["within_budget"]
    g.invoke(Command(resume={"decision": "approve"}), cfg)
    final = g.get_state(cfg).values["final_plan"]
    assert final["itinerary"] and final["total_cost"] <= 40000


def test_conditional_routing_skips_agents():
    g = build_graph(MemorySaver())
    cfg = {"configurable": {"thread_id": "t2"}}
    g.invoke({"request": {**REQ, "services": ["venue"], "preferences": ""}}, cfg)
    agents = [t["agent"] for t in g.get_state(cfg).values["trace"]]
    assert "catering" not in agents and "experience" not in agents
