"""The agents. Each reads the shared state and returns a partial update.

LLM agents:  intake, venue (select), planner (timeline text).
Rule-based:  insights, compliance, optimizer, so money and safety never
depend on model chance.
"""
from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from . import catalog, llm, tools
from .config import settings
from .guardrails import screen_request, validate_requirements
from .schemas import EventRequirements, Selection, Timeline

CATS = ["venue", "caterer", "decorator", "entertainment", "photographer"]


def _iso(req: dict) -> str | None:
    d = tools.parse_date(req.get("event_date", ""))
    return d.isoformat() if d else None


# ---------------------------------------------------------------- intake
def intake(state: dict) -> dict:
    text = state["user_request"]
    if reason := screen_request(text):
        return {"status": "refused", "final_message": reason, "log": [f"[intake] refused: {reason}"]}
    sys = ("You turn an event request into structured requirements for an Indian event planner. "
           "Convert '8 lakh' to 800000 and '1.5 crore' to 15000000. Set in_scope=false for anything that "
           "is not a genuine event-planning request. Only list extras the user actually asked for "
           "(decorator, entertainment for DJ/music/band, photographer). Keep the date text as written. "
           f"Today is {tools.today().isoformat()}.")
    req = llm.structured(EventRequirements, [SystemMessage(sys), HumanMessage(text)], "intake").model_dump()
    problems = [] if not req["in_scope"] else validate_requirements(req)
    d = tools.parse_date(req["event_date"])
    if req["in_scope"] and d and d < tools.today():
        problems.append(f"{d.strftime('%d %b %Y')} is in the past. Pick a future date.")
    if not req["in_scope"] or problems:
        msg = req.get("refusal_reason") or " ".join(problems)
        return {"requirements": req, "status": "refused", "final_message": msg,
                "log": [f"[intake] needs more info: {msg}"]}
    return {"requirements": req, "status": "running", "log": [
        f"[intake] {req['event_type']} in {req['city']}: {req['guest_count']} guests, "
        f"budget Rs {req['budget_inr']:,}"]}


# ----------------------------------------------------------------- venue
def venue(state: dict) -> dict:
    """RAG: filter the catalog, rank candidates, let the LLM choose among them,
    then overwrite names and prices from the catalog."""
    req, iso = state["requirements"], _iso(state["requirements"])
    query = " ".join(filter(None, [req["event_type"], req["setting"], req["diet"], req.get("cuisine"), req.get("vibe")]))
    cats = ["venue", "caterer"] + list(req["extras"])
    cands = {c: catalog.rank(query, catalog.eligible(c, req, iso))[:4] for c in cats}
    if not cands["venue"] or not cands["caterer"]:
        missing = "venue" if not cands["venue"] else "caterer"
        msg = (f"No {missing} in {req['city']} fits {req['guest_count']} guests"
               f"{' on ' + iso if iso else ''} with your preferences.")
        return {"shortlist": {}, "status": "rejected", "final_message": msg, "log": [f"[venue] {msg}"]}
    listing = "\n".join(f"- {c}: " + "; ".join(f"{v['id']} {v['name']} (Rs {v['price_inr']:,} {v['price_unit']}; {v.get('tags', '')})" for v in vs)
                        for c, vs in cands.items() if vs)
    sel = llm.structured(Selection, [
        SystemMessage("Pick exactly one vendor per category, using ONLY the ids listed. Prefer the best fit for "
                      "the event's style; do not invent vendors or prices. Give a one-sentence reason each."),
        HumanMessage(f"Event: {req}\n\nCandidates:\n{listing}")], "venue")
    chosen = {}
    for p in sel.picks:
        v = catalog.get(p.id)
        if v and v["id"] in {x["id"] for x in cands.get(p.category, [])}:
            chosen[p.category] = catalog.choice(v, p.reason)
    for c, vs in cands.items():  # fall back to top-ranked if the model skipped or erred
        chosen.setdefault(c, catalog.choice(vs[0], "Best match in the catalog."))
    return {"shortlist": chosen, "candidates": {c: [v["id"] for v in vs] for c, vs in cands.items()},
            "log": [f"[venue] shortlisted {', '.join(v['name'] for v in chosen.values())}"]}


# --------------------------------------------------------------- planner
def planner(state: dict) -> dict:
    req, sl = state["requirements"], state["shortlist"]
    lines, total = tools.budget_lines(sl, req["guest_count"])
    tl = llm.structured(Timeline, [
        SystemMessage("Write a realistic run-of-show for the event using only the vendors given, and a "
                      "one-paragraph summary. Do not mention prices."),
        HumanMessage(f"Event: {req}\nVendors: {[(c, v['name']) for c, v in sl.items()]}")], "planner")
    plan = {"timeline": [t.model_dump() for t in tl.timeline], "budget_breakdown": lines,
            "total_cost_inr": total, "summary": tl.summary}
    return {"plan": plan, "log": [f"[planner] total Rs {total:,} against budget Rs {req['budget_inr']:,}"]}


# -------------------------------------------------------------- insights
def insights(state: dict) -> dict:
    req, sl, plan = state["requirements"], state["shortlist"], state["plan"]
    d = tools.parse_date(req["event_date"])
    v = sl["venue"]
    wx = tools.weather_risk(req["city"], d, v.get("setting") or req["setting"])
    days = (d - tools.today()).days if d else None
    out = {"event_date_iso": d.isoformat() if d else None, "weekday": d.strftime("%A") if d else None,
           "days_until": days, "weather": wx, "checklist": tools.checklist(sl, d),
           "packages": catalog.packages(req, _iso(req), req["guest_count"], req["budget_inr"]),
           "per_guest_inr": round(plan["total_cost_inr"] / max(req["guest_count"], 1)),
           "health": tools.health(plan["total_cost_inr"], req["budget_inr"], req["guest_count"], v.get("capacity"), wx, days)}
    return {"insights": out, "log": [f"[insights] health {out['health']['score']}/100, weather risk {wx['risk']}"]}


# ------------------------------------------------------------ compliance
def compliance(state: dict) -> dict:
    req, sl, plan, ins = state["requirements"], state["shortlist"], state["plan"], state["insights"]
    total, budget = plan["total_cost_inr"], req["budget_inr"]
    v, problems, optimizable, risk = sl.get("venue"), [], False, "low"
    if not v:
        problems.append("No venue selected.")
    elif req["guest_count"] > v["capacity"]:
        problems.append(f"{v['name']} holds {v['capacity']} but {req['guest_count']} guests are expected.")
    over_pct = round((total - budget) / budget * 100) if budget else 0
    if total > budget:
        problems.append(f"Plan is Rs {total - budget:,} ({over_pct}%) over budget.")
        optimizable, risk = True, "medium"
    if ins["weather"].get("affects_plan"):
        problems.append(ins["weather"]["advice"])
        risk = "high"
    hard = [p for p in problems if "holds" in p or "No venue" in p]
    stuck_over = state.get("optimizer_stuck") and total > budget
    if hard or (stuck_over and over_pct > settings.HARD_OVERSPEND_PCT):
        decision, risk = "reject", "high"
    elif problems or total >= settings.APPROVAL_THRESHOLD_INR:
        decision = "needs_human"
        risk = "high" if risk == "high" else "medium"
        if total >= settings.APPROVAL_THRESHOLD_INR:
            problems.append(f"Plans of Rs {settings.APPROVAL_THRESHOLD_INR:,} or more need a person's approval.")
    else:
        decision = "approve_auto"
    res = {"decision": decision, "risk_level": risk, "violations": problems, "optimizable": optimizable,
           "rationale": "; ".join(problems) or "Within budget and policy."}
    return {"compliance": res, "log": [f"[compliance] {decision} ({risk} risk)"]}


# ------------------------------------------------------------- optimizer
def optimizer(state: dict) -> dict:
    """Greedy self-healing: apply the single cheapest valid swap, then replan.
    Last resort: drop the priciest optional extra."""
    req, sl = dict(state["requirements"]), dict(state["shortlist"])
    iso, guests = _iso(req), req["guest_count"]
    cost = lambda v: v["price_inr"] * (guests if v["price_unit"] == "per_plate" else 1)  # noqa: E731
    best = None
    for cat, cur in sl.items():
        for alt in catalog.eligible(cat, req, iso):
            saving = cost(cur) - cost(alt)
            if alt["id"] != cur["id"] and saving > 0 and (best is None or saving > best[0]):
                best = (saving, cat, cur, alt)
    attempts = state.get("optimizer_attempts", 0) + 1
    if best:
        saving, cat, cur, alt = best
        sl[cat] = catalog.choice(alt, f"Cheaper swap for {cur['name']}.")
        note = f"Swapped {cat} {cur['name']} for {alt['name']}, saving Rs {saving:,}."
        return {"shortlist": sl, "optimizer_attempts": attempts, "optimization_log": [note], "log": [f"[optimizer] {note}"]}
    extras = [c for c in req["extras"] if c in sl]
    if extras:
        drop = max(extras, key=lambda c: cost(sl[c]))
        note = f"Dropped {drop} ({sl[drop]['name']}), saving Rs {cost(sl[drop]):,}."
        req["extras"] = [c for c in req["extras"] if c != drop]
        del sl[drop]
        return {"shortlist": sl, "requirements": req, "optimizer_attempts": attempts,
                "optimization_log": [note], "log": [f"[optimizer] {note}"]}
    return {"optimizer_stuck": True, "optimizer_attempts": attempts,
            "optimization_log": ["Nothing cheaper fits your constraints."], "log": ["[optimizer] stuck"]}
