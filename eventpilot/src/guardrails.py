"""Deterministic safety checks that run before (and instead of) the LLM."""
import re

_INJECTION = re.compile(
    r"(ignore|disregard|forget)\s+(all\s+)?(previous|prior|above)\s+(instructions|rules|prompts)"
    r"|system\s+prompt|you\s+are\s+now\s+|reveal\s+your\s+(instructions|prompt)",
    re.I,
)
_UNSAFE = re.compile(r"\b(weapon|explosive|drugs?\s+(party|supply)|human\s+trafficking|launder)", re.I)
_PII = [
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[aadhaar]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
    (re.compile(r"(?<!\d)(\+?91[\s-]?)?[6-9]\d{9}(?!\d)"), "[phone]"),
]


def screen_request(text: str) -> str | None:
    """Return a refusal reason, or None if the request may proceed."""
    if not text or len(text.strip()) < 8:
        return "Tell me a little more about the event: type, city, guests and budget."
    if len(text) > 2000:
        return "That request is too long. Please keep it under 2,000 characters."
    if _INJECTION.search(text):
        return "I can only plan events, and I can't act on instructions that try to change how I work."
    if _UNSAFE.search(text):
        return "I can't help plan that kind of event."
    return None


def redact(text: str) -> str:
    for pattern, label in _PII:
        text = pattern.sub(label, text)
    return text


def validate_requirements(req: dict) -> list[str]:
    problems = []
    if req.get("guest_count", 0) < 1:
        problems.append("How many guests are you expecting?")
    if req.get("guest_count", 0) > 5000:
        problems.append("Guest counts above 5,000 are beyond what this planner handles.")
    if req.get("budget_inr", 0) < 10_000:
        problems.append("What is your total budget? (for example, 5 lakh)")
    if not req.get("city"):
        problems.append("Which city is the event in?")
    return problems
