"""Vendor retrieval tool: hybrid RAG (embeddings + BM25 keyword scoring).

The "R" in RAG: we retrieve a small set of grounded candidates from the
catalog so the venue/vendor agent can only pick from real entries (never
invent vendors).

Two signals are blended:
  * dense  - cosine similarity between an OpenAI embedding of the query and
             an embedding of every catalog entry (vectors are cached on disk
             and rebuilt automatically when the catalog changes)
  * sparse - a small BM25-style keyword score (exact words like "vegetarian",
             "projector", a city name)

If embeddings are unavailable (no API key, network error, or
RETRIEVAL_MODE=keyword) it silently falls back to keyword-only, so the offline
tests and demos keep working.

The exposed interface is unchanged:
    retrieve_vendors(query: str, k: int = 8) -> List[dict]
    get_vendor_by_id(vendor_id: str) -> dict | None
    load_catalog() -> Dict[str, dict]
    retrieval_mode() -> "hybrid" | "keyword"
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter
from functools import lru_cache
from math import log
from typing import Dict, List, Optional, Tuple

import numpy as np
from langchain_core.tools import tool

from ..config import KNOWLEDGE_BASE, settings

_TOKEN = re.compile(r"[a-zA-Z][a-zA-Z0-9-]+")
EMBEDDING_CACHE = KNOWLEDGE_BASE.parent / "embeddings.npz"

DENSE_WEIGHT = 0.6        # how much the embedding similarity counts
SPARSE_WEIGHT = 0.4       # how much the keyword score counts
CITY_BONUS = 1.0          # vendors in the city named in the query rank first (scores are 0..1)


def _tokens(text: str) -> List[str]:
    return [t.lower() for t in _TOKEN.findall(text or "")]


@lru_cache(maxsize=1)
def load_catalog() -> Dict[str, dict]:
    """Load vendors.json once, keyed by id."""
    raw = json.loads(KNOWLEDGE_BASE.read_text(encoding="utf-8"))
    return {item["id"]: item for item in raw}


def get_vendor_by_id(vendor_id: str) -> dict | None:
    return load_catalog().get(vendor_id)


def _doc_text(item: dict) -> str:
    return " ".join(
        [
            item.get("name", ""),
            item.get("type", ""),
            item.get("city", ""),
            item.get("setting", ""),
            item.get("description", ""),
            " ".join(item.get("tags", [])),
            " ".join(item.get("cuisine", [])) if isinstance(item.get("cuisine"), list) else "",
            item.get("diet", ""),
        ]
    )


# ----------------------------------------------------------------- sparse (BM25-ish)

@lru_cache(maxsize=1)
def _index() -> dict:
    """Precompute per-doc token lists + IDF for a tiny BM25-ish score."""
    catalog = load_catalog()
    docs = {vid: _tokens(_doc_text(v)) for vid, v in catalog.items()}
    df: Counter = Counter()
    for toks in docs.values():
        for t in set(toks):
            df[t] += 1
    n = max(len(docs), 1)
    idf = {t: log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
    return {"docs": docs, "idf": idf}


def _score(query_tokens: List[str], doc_tokens: List[str], idf: Dict[str, float]) -> float:
    if not doc_tokens:
        return 0.0
    counts = Counter(doc_tokens)
    score = 0.0
    for q in query_tokens:
        if counts.get(q):
            score += idf.get(q, 0.0) * (1 + log(counts[q]))
    return score


# ----------------------------------------------------------------- dense (embeddings)

def _normalise_rows(m: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return m / norms


def _catalog_fingerprint() -> str:
    """Changes whenever vendors.json or the embedding model changes."""
    h = hashlib.sha256()
    h.update(KNOWLEDGE_BASE.read_bytes())
    h.update(settings.EMBED_MODEL.encode())
    return h.hexdigest()


def _embed_documents(texts: List[str]) -> np.ndarray:
    from ..llm import get_embeddings  # imported lazily: offline use never needs a key

    return np.array(get_embeddings().embed_documents(texts), dtype="float32")


def _embed_query(text: str) -> np.ndarray:
    from ..llm import get_embeddings

    return np.array(get_embeddings().embed_query(text), dtype="float32")


def _dense_enabled() -> bool:
    if os.getenv("RETRIEVAL_MODE", "hybrid").lower() == "keyword":
        return False
    return bool(settings.OPENAI_API_KEY)


@lru_cache(maxsize=1)
def _vectors() -> Optional[Tuple[List[str], np.ndarray]]:
    """(vendor ids, unit-length embedding matrix), or None -> keyword-only."""
    if not _dense_enabled():
        return None
    catalog = load_catalog()
    ids = list(catalog)
    fingerprint = _catalog_fingerprint()

    if EMBEDDING_CACHE.exists():
        try:
            cached = np.load(EMBEDDING_CACHE, allow_pickle=False)
            if str(cached["fingerprint"]) == fingerprint and list(cached["ids"]) == ids:
                return ids, cached["vectors"]
        except Exception:
            pass  # unreadable cache: just rebuild it

    try:
        vectors = _normalise_rows(_embed_documents([_doc_text(catalog[i]) for i in ids]))
    except Exception:
        return None  # network / auth problem: fall back to keyword-only

    try:
        np.savez(EMBEDDING_CACHE, ids=np.array(ids), vectors=vectors,
                 fingerprint=np.array(fingerprint))
    except OSError:
        pass  # read-only folder (e.g. in Docker): recomputed on next start, which is cheap
    return ids, vectors


def retrieval_mode() -> str:
    """'hybrid' when embeddings are in use, otherwise 'keyword'."""
    return "hybrid" if _vectors() is not None else "keyword"


def _minmax(x: np.ndarray) -> np.ndarray:
    lo, hi = float(x.min()), float(x.max())
    if hi - lo < 1e-12:
        return np.zeros_like(x, dtype="float32")
    return ((x - lo) / (hi - lo)).astype("float32")


# ----------------------------------------------------------------- the tool

def rank_vendors(query: str, k: int = 8) -> List[dict]:
    """Plain-Python version of the tool (easier to unit-test and reuse)."""
    catalog = load_catalog()
    idx = _index()
    ids = list(catalog)

    keyword = np.array(
        [_score(_tokens(query), idx["docs"][i], idx["idf"]) for i in ids], dtype="float32"
    )
    score = _minmax(keyword)

    vec = _vectors()
    if vec is not None:
        try:
            q = _embed_query(query)
            q = q / (np.linalg.norm(q) or 1.0)
            sims = dict(zip(vec[0], vec[1] @ q))
            dense = np.array([sims[i] for i in ids], dtype="float32")
            score = DENSE_WEIGHT * _minmax(dense) + SPARSE_WEIGHT * score
        except Exception:
            pass  # embedding call failed: keep the keyword score

    q_lower = (query or "").lower()
    for n, vid in enumerate(ids):
        city = (catalog[vid].get("city") or "").lower()
        if city and city in q_lower:
            score[n] += CITY_BONUS

    order = np.argsort(-score, kind="stable")[:k]
    return [catalog[ids[n]] for n in order]


@tool
def retrieve_vendors(query: str, k: int = 8) -> List[dict]:
    """Return the top-k vendor records most relevant to `query`.

    Hybrid retrieval: embedding similarity blended with a keyword score, so the
    agent's choices stay grounded in the real catalog.
    """
    return rank_vendors(query, k)
