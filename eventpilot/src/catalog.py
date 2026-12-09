"""The vendor catalog and the retrieval step (RAG) over it.

Retrieval = hard filters (city, capacity, diet, date) + semantic ranking.
Semantic ranking uses OpenAI embeddings when a key is set and falls back to
keyword overlap otherwise, so the planner still works offline.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from .config import settings

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "vendors.json"


@lru_cache(maxsize=1)
def load() -> dict[str, dict]:
    return {v["id"]: v for v in json.loads(CATALOG_PATH.read_text())}


def get(vendor_id: str) -> dict | None:
    return load().get(vendor_id)


def eligible(category: str, req: dict, iso_date: str | None) -> list[dict]:
    """Vendors of `category` that satisfy the request's hard constraints."""
    out = []
    for v in load().values():
        if v["type"] != category or v["city"].lower() != req.get("city", "").lower():
            continue
        if iso_date and iso_date in v.get("booked_dates", []):
            continue
        if category == "venue":
            if v["capacity"] < req.get("guest_count", 0):
                continue
            want = req.get("setting", "any")
            if want != "any" and v["setting"] not in (want, "both"):
                continue
        if category == "caterer" and not _diet_ok(v["diet"], req.get("diet", "any")):
            continue
        out.append(v)
    return out


def _diet_ok(offered: str, wanted: str) -> bool:
    if wanted in ("any", "veg-and-nonveg"):
        return True
    if wanted == "veg":
        return offered in ("veg", "veg-and-nonveg")
    return offered in ("non-veg", "veg-and-nonveg")  # wanted non-veg


def _tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-z]+", s.lower()))


def _lexical(query: str, v: dict) -> float:
    q = _tokens(query)
    doc = _tokens(f"{v['name']} {v.get('tags', '')} {v.get('diet', '')} {v.get('setting', '')}")
    return len(q & doc) / (len(q) ** 0.5 or 1)


@lru_cache(maxsize=1)
def _doc_vectors() -> dict[str, np.ndarray]:
    from . import llm

    vs = list(load().values())
    vecs = llm.embeddings().embed_documents([f"{v['name']}: {v.get('tags', '')}" for v in vs])
    return {v["id"]: np.array(e) for v, e in zip(vs, vecs)}


def rank(query: str, vendors: list[dict]) -> list[dict]:
    """Best match first. Embeddings if available, otherwise keyword overlap."""
    if not vendors:
        return []
    scores = None
    if settings.OPENAI_API_KEY:
        try:
            from . import llm

            q = np.array(llm.embeddings().embed_query(query))
            docs = _doc_vectors()
            scores = {v["id"]: float(q @ docs[v["id"]] / (np.linalg.norm(q) * np.linalg.norm(docs[v["id"]]))) for v in vendors}
        except Exception:  # noqa: BLE001 - never let retrieval take the run down
            scores = None
    if scores is None:
        scores = {v["id"]: _lexical(query, v) for v in vendors}
    return sorted(vendors, key=lambda v: (-scores[v["id"]], v["price_inr"]))


def choice(v: dict, reason: str = "") -> dict:
    """Shortlist entry. Name and price always come from the catalog."""
    return {"id": v["id"], "name": v["name"], "type": v["type"], "price_inr": v["price_inr"],
            "price_unit": v["price_unit"], "reason": reason, "city": v["city"],
            "capacity": v.get("capacity"), "setting": v.get("setting")}


def packages(req: dict, iso_date: str | None, guests: int, budget: int) -> list[dict]:
    """Lean / Balanced / Luxe versions of the same event, from the real catalog."""
    from .tools import budget_lines

    cats = ["venue", "caterer"] + list(req.get("extras", []))
    pools = {c: sorted(eligible(c, req, iso_date), key=lambda v: v["price_inr"] * (guests if v["price_unit"] == "per_plate" else 1)) for c in cats}
    if any(not p for p in pools.values()):
        return []
    out = []
    for tier, label, pick in (("lean", "Lean", lambda p: p[0]), ("balanced", "Balanced", lambda p: p[len(p) // 2]),
                              ("luxe", "Luxe", lambda p: p[-1])):
        sl = {c: choice(pick(p)) for c, p in pools.items()}
        _, total = budget_lines(sl, guests)
        out.append({"tier": tier, "label": label, "vendors": {c: v["name"] for c, v in sl.items()},
                    "total_cost_inr": total, "per_guest_inr": round(total / max(guests, 1)),
                    "fits_budget": total <= budget})
    return out
