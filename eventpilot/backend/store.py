"""Plan storage. MongoDB when MONGO_URL is set, otherwise an in-memory dict
so the API runs with zero setup (data is lost on restart in that mode)."""
from __future__ import annotations

import threading
from typing import Optional

from src.config import settings


class MemoryStore:
    def __init__(self):
        self._d: dict[str, dict] = {}
        self._lock = threading.Lock()

    def put(self, plan: dict) -> None:
        with self._lock:
            self._d[plan["id"]] = plan

    def get(self, plan_id: str) -> Optional[dict]:
        with self._lock:
            return self._d.get(plan_id)

    def by_idem(self, key: str) -> Optional[dict]:
        with self._lock:
            return next((p for p in self._d.values() if p.get("idem") == key), None)

    def list(self, limit: int = 100) -> list[dict]:
        with self._lock:
            return sorted(self._d.values(), key=lambda p: p["created_at"], reverse=True)[:limit]

    def delete(self, plan_id: str) -> bool:
        with self._lock:
            return self._d.pop(plan_id, None) is not None

    def ping(self) -> bool:
        return True


class MongoStore:
    def __init__(self, url: str, db: str):
        from pymongo import MongoClient

        self._c = MongoClient(url, serverSelectionTimeoutMS=3000)
        self._col = self._c[db]["plans"]
        self._col.create_index("id", unique=True)
        self._col.create_index("idem", sparse=True)

    def put(self, plan: dict) -> None:
        self._col.replace_one({"id": plan["id"]}, plan, upsert=True)

    def get(self, plan_id: str) -> Optional[dict]:
        return self._col.find_one({"id": plan_id}, {"_id": 0})

    def by_idem(self, key: str) -> Optional[dict]:
        return self._col.find_one({"idem": key}, {"_id": 0})

    def list(self, limit: int = 100) -> list[dict]:
        return list(self._col.find({}, {"_id": 0}).sort("created_at", -1).limit(limit))

    def delete(self, plan_id: str) -> bool:
        return self._col.delete_one({"id": plan_id}).deleted_count > 0

    def ping(self) -> bool:
        try:
            self._c.admin.command("ping")
            return True
        except Exception:  # noqa: BLE001
            return False


def make_store():
    return MongoStore(settings.MONGO_URL, settings.DB_NAME) if settings.MONGO_URL else MemoryStore()
