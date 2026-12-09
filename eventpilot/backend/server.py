"""Festa API: plan creation (plain + live SSE), host approval, exports, guest RSVPs."""
from __future__ import annotations

import hmac
import json
import secrets
import threading
import time
import uuid
from collections import defaultdict, deque

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from src import runner
from src.config import settings
from src.exporters import to_ics, to_markdown
from src.guardrails import redact
from src.llm import LLMUnavailable

from .store import make_store

app = FastAPI(title="Festa API")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
                   allow_methods=["*"], allow_headers=["*"], expose_headers=["Retry-After"])
store = make_store()
_runs = threading.BoundedSemaphore(4)  # at most 4 graph runs at once


# ------------------------------------------------------------ rate limit
class RateLimiter:
    def __init__(self, per_minute: int):
        self.n, self.hits, self.lock = per_minute, defaultdict(deque), threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= self.n:
                raise HTTPException(429, "Too many requests. Try again shortly.",
                                    headers={"Retry-After": str(int(60 - (now - q[0])) + 1)})
            q.append(now)


plan_limit = RateLimiter(settings.RATE_LIMIT_PER_MINUTE)
rsvp_limit = RateLimiter(30)


def client_ip(r: Request) -> str:
    return r.client.host if r.client else "unknown"


def is_admin(token: str | None) -> bool:
    return bool(settings.ADMIN_TOKEN and token and hmac.compare_digest(token, settings.ADMIN_TOKEN))


def admin_only(x_admin_token: str | None = Header(default=None)):
    if not is_admin(x_admin_token):
        raise HTTPException(401, "Admin token required.")


# ---------------------------------------------------------------- models
class PlanIn(BaseModel):
    request: str = Field(min_length=1, max_length=2000)


class DecisionIn(BaseModel):
    decision: str = Field(pattern="^(approve|decline)$")


class RsvpIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    attending: bool
    plus_ones: int = Field(default=0, ge=0, le=5)
    diet: str = Field(default="any", pattern="^(veg|non-veg|any)$")


# --------------------------------------------------------------- helpers
def _record(snap: dict, request: str, host_key: str, idem: str | None) -> dict:
    snap = {k: v for k, v in snap.items() if k != "candidates"}
    return {"id": uuid.uuid4().hex[:10], "host_key": host_key, "idem": idem, "created_at": time.time(),
            "request": redact(request), "rsvps": [], **snap}


def _sync(plan: dict, snap: dict) -> dict:
    plan.update({k: v for k, v in snap.items() if k not in ("candidates", "thread")})
    plan["thread"] = snap.get("thread", plan.get("thread"))
    store.put(plan)
    return plan


def _summary(plan: dict) -> dict:
    yes = [r for r in plan["rsvps"] if r["attending"]]
    heads = sum(1 + r["plus_ones"] for r in yes)
    return {"responses": len(plan["rsvps"]), "attending": heads, "declined": len(plan["rsvps"]) - len(yes),
            "veg": sum(1 + r["plus_ones"] for r in yes if r["diet"] == "veg"),
            "non_veg": sum(1 + r["plus_ones"] for r in yes if r["diet"] == "non-veg"),
            "expected": (plan.get("requirements") or {}).get("guest_count", 0)}


def public(plan: dict, admin: bool = False) -> dict:
    out = {k: v for k, v in plan.items() if k not in ("host_key", "idem", "rsvps", "thread")}
    out["rsvp_summary"] = _summary(plan)
    if admin:
        out["rsvps"] = plan["rsvps"]
    return out


def _load(plan_id: str) -> dict:
    plan = store.get(plan_id)
    if not plan:
        raise HTTPException(404, "Plan not found.")
    return plan


def _llm_guard(fn):
    try:
        return fn()
    except LLMUnavailable as e:
        raise HTTPException(503, str(e))


# ----------------------------------------------------------------- routes
@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/ready")
def ready():
    if not store.ping():
        raise HTTPException(503, "Database unreachable.")
    return {"ready": True, "llm_configured": bool(settings.OPENAI_API_KEY)}


@app.post("/api/plans")
def create_plan(body: PlanIn, request: Request, idempotency_key: str | None = Header(default=None)):
    if idempotency_key and (prev := store.by_idem(idempotency_key)):
        return public(prev)  # retried POST: return the original, no second LLM run
    plan_limit.check(client_ip(request))
    if not _runs.acquire(blocking=False):
        raise HTTPException(503, "The planner is busy. Try again in a moment.", headers={"Retry-After": "5"})
    try:
        snap = _llm_guard(lambda: runner.run(body.request))
    finally:
        _runs.release()
    host_key = secrets.token_urlsafe(16)
    plan = _record(snap, body.request, host_key, idempotency_key)
    plan["thread"] = snap["thread"]
    store.put(plan)
    return {**public(plan), "host_key": host_key}


@app.post("/api/plans/stream")
def stream_plan(body: PlanIn, request: Request):
    """Server-Sent Events: one `step` per agent, then a final `done` with the plan."""
    plan_limit.check(client_ip(request))
    if not _runs.acquire(blocking=False):
        raise HTTPException(503, "The planner is busy. Try again in a moment.", headers={"Retry-After": "5"})
    thread = runner.new_thread()

    def sse(event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    def gen():
        try:
            for ev in runner.stream(body.request, thread):
                if "done" in ev:
                    host_key = secrets.token_urlsafe(16)
                    plan = _record({**ev["done"], "thread": thread}, body.request, host_key, None)
                    plan["thread"] = thread
                    store.put(plan)
                    yield sse("done", {**public(plan), "host_key": host_key})
                else:
                    yield sse("step", ev)
        except LLMUnavailable as e:
            yield sse("error", {"detail": str(e)})
        except Exception:  # noqa: BLE001
            yield sse("error", {"detail": "Something went wrong while planning. Please try again."})
        finally:
            _runs.release()

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/plans", dependencies=[Depends(admin_only)])
def list_plans():
    return [public(p) for p in store.list()]


@app.get("/api/plans/{plan_id}")
def get_plan(plan_id: str, x_admin_token: str | None = Header(default=None)):
    return public(_load(plan_id), admin=is_admin(x_admin_token))


@app.post("/api/plans/{plan_id}/decision")
def decide(plan_id: str, body: DecisionIn, x_host_key: str | None = Header(default=None),
           x_admin_token: str | None = Header(default=None)):
    """Approve or decline a plan that is waiting. Needs the host key from creation (or the admin token)."""
    plan = _load(plan_id)
    if not (is_admin(x_admin_token) or (x_host_key and hmac.compare_digest(x_host_key, plan["host_key"]))):
        raise HTTPException(401, "Only the host can approve this plan.")
    if plan.get("status") != "needs_approval":
        raise HTTPException(409, "This plan isn't waiting for approval.")
    snap = _llm_guard(lambda: runner.decide(plan["thread"], body.decision))
    return public(_sync(plan, snap))


@app.delete("/api/plans/{plan_id}", dependencies=[Depends(admin_only)])
def delete_plan(plan_id: str):
    if not store.delete(plan_id):
        raise HTTPException(404, "Plan not found.")
    return {"deleted": True}


def _exportable(plan_id: str) -> dict:
    plan = _load(plan_id)
    if not plan.get("plan"):
        raise HTTPException(409, "This plan has nothing to export yet.")
    return plan


@app.get("/api/plans/{plan_id}/export.ics")
def export_ics(plan_id: str):
    return Response(to_ics(_exportable(plan_id)), media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="festa-{plan_id}.ics"'})


@app.get("/api/plans/{plan_id}/invite.ics")
def invite_ics(plan_id: str):
    return Response(to_ics(_exportable(plan_id), guest=True), media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="invite-{plan_id}.ics"'})


@app.get("/api/plans/{plan_id}/export.md", response_class=PlainTextResponse)
def export_md(plan_id: str):
    return to_markdown(_exportable(plan_id))


@app.get("/api/plans/{plan_id}/invite")
def invite(plan_id: str):
    """What a guest sees: event basics, timeline and headcount. No costs, no host checklist."""
    p = _load(plan_id)
    if p.get("status") != "booked":
        raise HTTPException(409, "The host hasn't confirmed this event yet.")
    req, ins = p["requirements"], p["insights"]
    return {"id": p["id"], "event_type": req["event_type"], "city": req["city"], "date": ins["event_date_iso"],
            "weekday": ins["weekday"], "venue": p["shortlist"]["venue"]["name"],
            "timeline": p["plan"]["timeline"], "summary": p["plan"]["summary"],
            "rsvp_summary": {k: v for k, v in _summary(p).items() if k in ("attending", "expected")}}


@app.post("/api/plans/{plan_id}/rsvp")
def rsvp(plan_id: str, body: RsvpIn, request: Request):
    rsvp_limit.check(client_ip(request))
    p = _load(plan_id)
    if p.get("status") != "booked":
        raise HTTPException(409, "RSVPs open once the host confirms the event.")
    name = body.name.strip()
    entry = {**body.model_dump(), "name": name, "at": time.time()}
    # answering again updates your RSVP instead of counting you twice
    for i, r in enumerate(p["rsvps"]):
        if r["name"].lower() == name.lower():
            p["rsvps"][i] = entry
            break
    else:
        p["rsvps"].append(entry)
    store.put(p)
    return {"ok": True, "summary": {k: v for k, v in _summary(p).items() if k in ("attending", "expected")}}
