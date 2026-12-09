"""Deterministic tools: dates, weather, budget, checklist, health score.
No LLM here, so numbers are exact and testable."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def today() -> date:
    return date.today()


def parse_date(text: str, ref: date | None = None) -> date | None:
    """ISO, dd/mm/yyyy, 'Dec 18', '18 December', 'in 3 weeks', 'next saturday'."""
    if not text:
        return None
    ref = ref or today()
    t = text.strip().lower()
    if m := re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t):
        return _safe(int(m[1]), int(m[2]), int(m[3]))
    if m := re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", t):
        return _safe(int(m[3]), int(m[2]), int(m[1]))
    if m := re.search(r"in\s+(\d+)\s+(day|week|month)s?", t):
        n, unit = int(m[1]), m[2]
        return ref + timedelta(days=n * {"day": 1, "week": 7, "month": 30}[unit])
    if m := re.search(r"next\s+(" + "|".join(WEEKDAYS) + ")", t):
        delta = (WEEKDAYS.index(m[1]) - ref.weekday()) % 7 or 7
        return ref + timedelta(days=delta)
    mon = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+" + mon, t) or None
    if m:
        d, mo = int(m[1]), MONTHS[m[2]]
    else:
        m2 = re.search(mon + r"\s+(\d{1,2})", t)
        if not m2:
            return None
        d, mo = int(m2[2]), MONTHS[m2[1]]
    y = ref.year
    candidate = _safe(y, mo, d)
    if candidate and candidate < ref:
        candidate = _safe(y + 1, mo, d)
    return candidate


def _safe(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


# rain probability by month (Jan..Dec), rough seasonal climatology
RAIN = {
    "mumbai": [.02, .02, .02, .03, .08, .55, .90, .85, .60, .20, .05, .02],
    "bangalore": [.05, .05, .10, .25, .40, .45, .50, .55, .60, .55, .30, .10],
    "delhi": [.12, .12, .08, .05, .08, .25, .65, .70, .40, .05, .02, .06],
    "hyderabad": [.04, .05, .08, .12, .15, .45, .55, .60, .55, .30, .08, .04],
}


def weather_risk(city: str, d: date | None, setting: str) -> dict:
    table = RAIN.get((city or "").lower())
    if not table or not d:
        return {"risk": "unknown", "advice": "Add a date and city to get a weather read."}
    p = table[d.month - 1]
    outdoor = setting in ("outdoor", "both")
    risk = "high" if p >= .5 else "medium" if p >= .25 else "low"
    advice = {
        "low": "Dry season: weather is unlikely to cause trouble.",
        "medium": "Showers are possible. Keep a covered backup area.",
        "high": "Monsoon: expect heavy rain." + (" An outdoor setup needs a roofed fallback." if outdoor else ""),
    }[risk]
    return {"month": d.strftime("%B"), "rain_probability": p, "risk": risk, "advice": advice,
            "affects_plan": outdoor and risk == "high"}


UNIT_LABEL = {"per_day": "Venue (1 day)", "per_plate": "Catering", "flat": ""}


def budget_lines(shortlist: dict, guests: int) -> tuple[list[dict], int]:
    """Exact budget: venue per day, caterer per plate x guests, extras flat."""
    lines = []
    for cat, v in shortlist.items():
        if not v:
            continue
        amount = v["price_inr"] * (guests if v["price_unit"] == "per_plate" else 1)
        lines.append({"category": cat, "vendor": v["name"], "amount_inr": amount})
    return lines, sum(l["amount_inr"] for l in lines)


CHECKLIST = {
    "venue": [(60, "Pay the venue deposit and confirm the date in writing")],
    "caterer": [(21, "Finalise the menu tasting and headcount with the caterer")],
    "decorator": [(14, "Approve the decor mock-up and colour palette")],
    "entertainment": [(14, "Share the song list and run-of-show with the entertainers")],
    "photographer": [(10, "Send the photographer a must-capture shot list")],
}


def checklist(shortlist: dict, d: date | None) -> list[dict]:
    if not d:
        return []
    items = [(3, "Send guests the final details and the RSVP link"), (1, "Confirm arrival times with every vendor")]
    for cat in shortlist:
        items += CHECKLIST.get(cat, [])
    out = []
    for days, task in sorted(items, reverse=True):
        due = d - timedelta(days=days)
        out.append({"due": due.isoformat(), "days_before": days, "task": task, "urgent": due < today()})
    return out


def health(plan_total: int, budget: int, guests: int, capacity: int | None, weather: dict,
           days_until: int | None) -> dict:
    """0-100 score with an explained breakdown."""
    f = []
    ratio = plan_total / budget if budget else 9
    b = 40 if ratio <= .9 else 32 if ratio <= 1 else 15 if ratio <= 1.1 else 0
    f.append({"name": "Budget headroom", "score": b, "max": 40,
              "note": f"Plan uses {round(ratio * 100)}% of your budget."})
    fill = guests / capacity if capacity else 1
    c = 25 if .4 <= fill <= .9 else 15 if fill <= 1 else 0
    f.append({"name": "Venue fit", "score": c, "max": 25, "note": f"Venue is {round(fill * 100)}% full."})
    w = {"low": 20, "medium": 12, "high": 4, "unknown": 10}[weather.get("risk", "unknown")]
    f.append({"name": "Weather", "score": w, "max": 20, "note": weather.get("advice", "")})
    lead = 15 if days_until is None else 15 if days_until >= 30 else 8 if days_until >= 10 else 2
    f.append({"name": "Lead time", "score": lead, "max": 15,
              "note": "Plenty of time to book." if lead == 15 else "Tight: book quickly."})
    total = sum(x["score"] for x in f)
    return {"score": total, "grade": "A" if total >= 85 else "B" if total >= 70 else "C" if total >= 50 else "D",
            "factors": f}
