import os
import sqlite3
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from .graph import build_graph
from .rag.retriever import get_retriever
from .schemas import Decision, EventRequest

DB_PATH = os.getenv("CHECKPOINT_DB", "data/checkpoints.sqlite")
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
graph = build_graph(SqliteSaver(sqlite3.connect(DB_PATH, check_same_thread=False)))

app = FastAPI(title="EventPilot AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _cfg(plan_id: str) -> dict:
    return {"configurable": {"thread_id": plan_id}}


def _snapshot(plan_id: str) -> dict:
    snap = graph.get_state(_cfg(plan_id))
    if not snap.values:
        raise HTTPException(404, "Plan not found")
    v = snap.values
    awaiting = "human_approval" in snap.next
    return {
        "plan_id": plan_id,
        "status": "awaiting_approval" if awaiting else v.get("status", "completed"),
        "request": v.get("request"),
        "budget": v.get("budget"),
        "revision": v.get("revision", 0),
        "proposal": v.get("proposal") if awaiting else None,
        "final_plan": v.get("final_plan"),
        "trace": v.get("trace", []),
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/meta")
def meta():
    return {"cities": get_retriever().cities(),
            "event_types": ["wedding", "corporate", "birthday", "conference", "anniversary"]}


@app.post("/api/plans")
def create_plan(req: EventRequest):
    plan_id = uuid.uuid4().hex[:12]
    graph.invoke({"request": req.model_dump()}, _cfg(plan_id))   # runs until the approval interrupt
    return _snapshot(plan_id)


@app.get("/api/plans/{plan_id}")
def get_plan(plan_id: str):
    return _snapshot(plan_id)


@app.post("/api/plans/{plan_id}/decision")
def decide(plan_id: str, decision: Decision):
    if _snapshot(plan_id)["status"] != "awaiting_approval":
        raise HTTPException(409, "Plan is not awaiting approval")
    graph.invoke(Command(resume=decision.model_dump()), _cfg(plan_id))
    return _snapshot(plan_id)
