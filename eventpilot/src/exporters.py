"""Calendar (.ics) and Markdown exports."""
from __future__ import annotations

from datetime import datetime, timezone


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def to_ics(snap: dict, guest: bool = False) -> str:
    """Event + (for hosts) every checklist deadline. Guests get no costs or prep tasks."""
    req, ins = snap["requirements"], snap["insights"]
    if not ins.get("event_date_iso"):
        return ""
    ymd = ins["event_date_iso"].replace("-", "")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    venue = snap["shortlist"]["venue"]["name"]
    ev = [("Event", f"{req['event_type'].title()} in {req['city']}", ymd, f"Venue: {venue}", venue)]
    if not guest:
        ev += [("Task", t["task"], t["due"].replace("-", ""), "", "") for t in ins["checklist"]]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Festa//EN"]
    for i, (kind, title, day, desc, loc) in enumerate(ev):
        lines += ["BEGIN:VEVENT", f"UID:{kind}{i}-{ymd}@festa", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{day}",
                  f"SUMMARY:{_esc(title)}"]
        if desc: lines.append(f"DESCRIPTION:{_esc(desc)}")
        if loc: lines.append(f"LOCATION:{_esc(loc)}")
        lines.append("END:VEVENT")
    return "\r\n".join(lines + ["END:VCALENDAR"]) + "\r\n"


def to_markdown(snap: dict) -> str:
    req, plan, ins = snap["requirements"], snap["plan"], snap["insights"]
    out = [f"# {req['event_type'].title()} in {req['city']}", "", plan["summary"], "", "## Vendors"]
    out += [f"- **{c.title()}**: {v['name']}. {v['reason']}" for c, v in snap["shortlist"].items()]
    out += ["", "## Budget", "| Item | Vendor | Amount |", "|---|---|---|"]
    out += [f"| {l['category'].title()} | {l['vendor']} | Rs {l['amount_inr']:,} |" for l in plan["budget_breakdown"]]
    out += [f"| **Total** | | **Rs {plan['total_cost_inr']:,}** |", "", "## Run of show"]
    out += [f"- {t['time']}: {t['activity']}" for t in plan["timeline"]]
    out += ["", "## Countdown"] + [f"- {c['due']}: {c['task']}" for c in ins["checklist"]]
    return "\n".join(out) + "\n"
