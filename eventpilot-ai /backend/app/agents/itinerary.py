"""Agent 6 - Itinerary & final report (runs only after human approval)."""
from datetime import datetime, timedelta

from ..llm import llm_text
from . import log


def itinerary(state: dict) -> dict:
    req, sel = state["request"], state["selection"]
    start = datetime.strptime(req.get("start_time", "18:00"), "%H:%M")
    t = lambda h: (start + timedelta(hours=h)).strftime("%H:%M")

    rows = []
    if "venue" in sel:
        rows.append((t(-3), f"Venue access & load-in at {sel['venue']['name']}"))
    if "decor" in sel:
        rows.append((t(-2), f"{sel['decor']['name']} sets up decor"))
    if "catering" in sel:
        rows.append((t(-1), f"{sel['catering']['name']} kitchen prep"))
    rows.append((t(0), "Guests arrive & welcome"))
    if "entertainment" in sel:
        rows.append((t(0.5), f"{sel['entertainment']['name']} opens the evening"))
    if "catering" in sel:
        rows.append((t(1.5), "Dinner service"))
    rows.append((t(3), "Main programme / dancing"))
    rows.append((t(5), "Wrap-up & vendor teardown"))

    event = f'{req["event_type"]} for {req["guests"]} guests in {req["city"]}'
    summary = llm_text(
        f"Write a warm 3-sentence executive summary for this {event}. "
        f"Vendors: {[(c, v['name']) for c, v in sel.items()]}. Total ${state['total_cost']:,.0f}."
    ) or f"Your {event} is fully planned with {len(sel)} vendors for ${state['total_cost']:,.0f} (budget ${state['budget']:,.0f})."

    final = {
        "summary": summary,
        "event": req,
        "vendors": [{**v, "category": c} for c, v in sel.items()],
        "total_cost": state["total_cost"],
        "budget": state["budget"],
        "itinerary": [{"time": a, "activity": b} for a, b in rows],
    }
    return {"final_plan": final, "status": "completed", "trace": log("itinerary", "Final plan & itinerary generated.")}
