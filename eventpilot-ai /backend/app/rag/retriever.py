"""Retrieval-augmented vendor discovery (TF-IDF over a vendor knowledge base).

Swap `VendorRetriever` for a vector DB (Chroma/pgvector) + embeddings without
touching the agents: they only call `.search()`.
"""
import json
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA = Path(__file__).parent / "vendors.json"


def estimate_cost(vendor: dict, guests: int) -> float:
    return vendor["price"] * guests if vendor["pricing"] == "per_person" else vendor["price"]


class VendorRetriever:
    def __init__(self, path: Path = DATA):
        self.vendors = json.loads(path.read_text())
        docs = [f'{v["name"]} {v["category"]} {v["tags"]} {v["description"]}' for v in self.vendors]
        self.vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vec.fit_transform(docs)

    def cities(self) -> list[str]:
        return sorted({v["city"] for v in self.vendors})

    def search(self, category: str, query: str, city: str, guests: int, k: int = 5) -> list[dict]:
        sims = cosine_similarity(self.vec.transform([query]), self.matrix)[0]
        top = max((s for v, s in zip(self.vendors, sims) if v["category"] == category), default=0) or 1
        results = []
        for v, sim in zip(self.vendors, sims):
            if v["category"] != category or v["city"].lower() != city.lower():
                continue
            if v["capacity"] and v["capacity"] < guests:      # hard constraint
                continue
            score = 0.7 * (float(sim) / float(top)) + 0.3 * (v["rating"] / 5)   # relevance + quality
            results.append({**v, "cost": round(estimate_cost(v, guests), 2), "score": round(score, 4)})
        return sorted(results, key=lambda r: r["score"], reverse=True)[:k]


@lru_cache(maxsize=1)
def get_retriever() -> VendorRetriever:
    return VendorRetriever()
