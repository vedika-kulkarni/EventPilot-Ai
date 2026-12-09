"""Agent 1 - Planner: parses the brief and decides which agents must run (conditional routing)."""
from . import log

CAT_TO_AGENT = {"venue": "venue", "catering": "catering", "entertainment": "experience", "decor": "experience"}
AGENT_ORDER = ["venue", "catering", "experience"]
KEYWORDS = {
    "entertainment": ["dj", "band", "live music", "comedian", "music"],
    "decor": ["flower", "floral", "decor", "lighting", "balloon"],
    "catering": ["vegan", "vegetarian", "buffet", "dinner", "food", "halal"],
}


def planner(state: dict) -> dict:
    req = state["request"]
    cats = [c for c in req.get("services", []) if c in CAT_TO_AGENT]
    notes = req.get("preferences", "").lower()
    for cat, words in KEYWORDS.items():           # infer needs from free-text notes
        if cat not in cats and any(w in notes for w in words):
            cats.append(cat)
    pending = [a for a in AGENT_ORDER if any(CAT_TO_AGENT[c] == a for c in cats)]
    return {
        "categories": cats,
        "pending_agents": pending,
        "budget": req["budget"],
        "revision": 0,
        "excluded": [],
        "candidates": {},
        "status": "planning",
        "trace": log("planner", f"Plan for {req['guests']} guests in {req['city']}. Routing to: {', '.join(pending) or 'none'}."),
    }
