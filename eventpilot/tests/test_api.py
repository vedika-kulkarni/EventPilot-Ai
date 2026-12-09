import pytest
from fastapi.testclient import TestClient

from conftest import req
from backend import server
from backend.store import MemoryStore
from src.config import settings


@pytest.fixture
def client(fake, monkeypatch):
    monkeypatch.setattr(server, "store", MemoryStore())
    monkeypatch.setattr(server, "plan_limit", server.RateLimiter(100))
    return TestClient(server.app)


def big(fake):
    fake.req = req(event_type="wedding", city="Bangalore", guest_count=150, budget_inr=900000,
                   extras=["decorator"], event_date="2027-03-05")


def test_create_then_host_approves(client, fake):
    big(fake)
    r = client.post("/api/plans", json={"request": "wedding in Bangalore for 150 guests, 9 lakh"})
    assert r.status_code == 200 and r.json()["status"] == "needs_approval"
    pid, key = r.json()["id"], r.json()["host_key"]
    assert "host_key" not in client.get(f"/api/plans/{pid}").json()
    assert client.post(f"/api/plans/{pid}/decision", json={"decision": "approve"}).status_code == 401
    ok = client.post(f"/api/plans/{pid}/decision", json={"decision": "approve"}, headers={"X-Host-Key": key})
    assert ok.json()["status"] == "booked"
    assert client.post(f"/api/plans/{pid}/decision", json={"decision": "approve"},
                       headers={"X-Host-Key": key}).status_code == 409


def test_idempotency_key_prevents_second_run(client, fake):
    fake.req = req()
    h = {"Idempotency-Key": "abc-123"}
    a = client.post("/api/plans", json={"request": "birthday party in Delhi for 40"}, headers=h).json()
    n = len(fake.calls)
    b = client.post("/api/plans", json={"request": "birthday party in Delhi for 40"}, headers=h).json()
    assert a["id"] == b["id"] and len(fake.calls) == n


def test_admin_routes_need_token(client, fake, monkeypatch):
    old = settings.ADMIN_TOKEN
    object.__setattr__(settings, "ADMIN_TOKEN", "s3cret")  # settings is frozen
    try:
        assert client.get("/api/plans").status_code == 401
        assert client.get("/api/plans", headers={"X-Admin-Token": "wrong"}).status_code == 401
        assert client.get("/api/plans", headers={"X-Admin-Token": "s3cret"}).status_code == 200
    finally:
        object.__setattr__(settings, "ADMIN_TOKEN", old)


def test_rsvp_flow_dedupes_and_hides_names(client, fake):
    fake.req = req()
    pid = client.post("/api/plans", json={"request": "birthday party in Delhi for 40"}).json()["id"]
    body = {"name": "Asha", "attending": True, "plus_ones": 1, "diet": "veg"}
    assert client.post(f"/api/plans/{pid}/rsvp", json=body).status_code == 200
    client.post(f"/api/plans/{pid}/rsvp", json={**body, "name": "asha", "plus_ones": 2})
    pub = client.get(f"/api/plans/{pid}").json()
    assert pub["rsvp_summary"]["attending"] == 3 and "rsvps" not in pub
    assert client.get(f"/api/plans/{pid}/invite").json().get("shortlist") is None


def test_rate_limit_returns_429(client, fake, monkeypatch):
    fake.req = req()
    monkeypatch.setattr(server, "plan_limit", server.RateLimiter(1))
    p = {"request": "birthday party in Delhi for 40"}
    assert client.post("/api/plans", json=p).status_code == 200
    r = client.post("/api/plans", json=p)
    assert r.status_code == 429 and "retry-after" in r.headers


def test_stream_sends_steps_then_done(client, fake):
    fake.req = req()
    r = client.post("/api/plans/stream", json={"request": "birthday party in Delhi for 40"})
    assert r.text.count("event: step") >= 5 and "event: done" in r.text


def test_exports_served(client, fake):
    fake.req = req()
    pid = client.post("/api/plans", json={"request": "birthday party in Delhi for 40"}).json()["id"]
    assert "BEGIN:VCALENDAR" in client.get(f"/api/plans/{pid}/export.ics").text
    assert "## Budget" in client.get(f"/api/plans/{pid}/export.md").text
