"""Agent 5 - Budget optimizer.

Starts from the most relevant vendor per category, then greedily swaps to cheaper
vendors with the best (savings / relevance-lost) ratio until the plan fits the
budget. If there is slack left it upgrades where it buys the most relevance.
Re-runs on every human "revise" with the new budget and exclusions.
"""
from ..llm import llm_text
from . import log


def _total(sel: dict) -> float:
    return round(sum(v["cost"] for v in sel.values()), 2)


def _brief(v: dict) -> dict:
    return {"id": v["id"], "name": v["name"], "cost": v["cost"], "score": v["score"]}


def budget_optimizer(state: dict) -> dict:
    budget = state["budget"]
    excluded = set(state.get("excluded", []))
    pools, selection, gaps, notes = {}, {}, [], []

    for cat, cands in state.get("candidates", {}).items():
        pool = [c for c in cands if c["id"] not in excluded]
        if not pool:
            gaps.append(cat)
            continue
        pools[cat], selection[cat] = pool, pool[0]

    total = _total(selection)
    while total > budget:                                   # downgrade pass
        best = None
        for cat, cur in selection.items():
            for cand in pools[cat]:
                if cand["cost"] < cur["cost"]:
                    ratio = (cur["cost"] - cand["cost"]) / (max(cur["score"] - cand["score"], 0) + 0.02)
                    if best is None or ratio > best[0]:
                        best = (ratio, cat, cand)
        if not best:
            break
        _, cat, cand = best
        notes.append(f"Swapped {cat}: {selection[cat]['name']} -> {cand['name']} (saves ${selection[cat]['cost'] - cand['cost']:,.0f})")
        selection[cat] = cand
        total = _total(selection)

    while True:                                             # upgrade pass (uses slack)
        slack, best = budget - total, None
        for cat, cur in selection.items():
            for cand in pools[cat]:
                extra = cand["cost"] - cur["cost"]
                if cand["score"] > cur["score"] and extra <= slack:
                    gain = cand["score"] - cur["score"]
                    if best is None or gain > best[0]:
                        best = (gain, cat, cand)
        if not best:
            break
        _, cat, cand = best
        notes.append(f"Upgraded {cat}: {selection[cat]['name']} -> {cand['name']}")
        selection[cat] = cand
        total = _total(selection)

    within = total <= budget and not gaps
    if total > budget:
        notes.append(f"Still ${total - budget:,.0f} over budget with the cheapest options - raise the budget or drop a service.")
    for g in gaps:
        notes.append(f"No available {g} vendor matches (capacity/city/exclusions).")

    rationale = llm_text(
        "In 2 sentences, explain this event vendor plan to the client.\n"
        f"Budget ${budget:,.0f}, total ${total:,.0f}. Picks: {[(c, v['name'], v['cost']) for c, v in selection.items()]}. Notes: {notes}"
    ) or f"Selected {len(selection)} vendors totalling ${total:,.0f} against a ${budget:,.0f} budget."

    proposal = {
        "selection": [
            {**v, "category": cat, "alternatives": [_brief(c) for c in pools[cat] if c["id"] != v["id"]]}
            for cat, v in selection.items()
        ],
        "total_cost": total,
        "budget": budget,
        "remaining": round(budget - total, 2),
        "within_budget": within,
        "notes": notes,
        "rationale": rationale,
        "revision": state.get("revision", 0),
    }
    return {
        "selection": selection,
        "total_cost": total,
        "within_budget": within,
        "proposal": proposal,
        "status": "awaiting_approval",
        "trace": log("budget_optimizer", f"Revision {state.get('revision', 0)}: total ${total:,.0f} / budget ${budget:,.0f}. {len(notes)} adjustments."),
    }
