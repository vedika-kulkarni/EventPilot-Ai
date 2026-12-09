# EventPilot AI - Multi-Agent Event Planning System

A LangGraph system of six specialised agents that turns a plain-language brief
("Plan a wedding in Pune for 200 guests, budget 8 lakh, on 2030-12-18") into a costed,
policy-checked event plan, with a human approving before anything is "booked".

**Stack:** Python, LangGraph, FastAPI, React, Tailwind CSS, Docker (MongoDB for storage,
SQLite for graph checkpoints).

## What it does

| Capability | Where |
|---|---|
| Six agents: Intake, Venue & Vendor (RAG), Planner, Insights, Compliance, Budget Optimizer | `src/agents/` |
| Hybrid retrieval-augmented vendor discovery (OpenAI embeddings + BM25 keywords, 64-vendor catalog) | `src/tools/retrieval.py` |
| Conditional routing (refuse / reject / optimize / auto-approve / ask a human) | `src/graph.py` |
| Budget optimizer: greedy vendor swaps that respect city, capacity, date and diet | `src/agents/optimizer.py` |
| Human-in-the-loop approval with durable SQLite checkpoints | `human_approval_node`, `make_sqlite_checkpointer` |
| Iterative budget refinement: the human can send a plan back with a new budget (up to 3 times) and the optimizer re-plans | `human_approval_node`, `POST /api/plans/{id}/decision` |
| Live agent trace over Server-Sent Events | `POST /api/plans/stream` |
| React + Tailwind UI, wired to the API | `frontend/` |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the graph, state and design notes.

## The graph

```
intake -> research (RAG) -> planner -> insights -> compliance
compliance -> optimizer -> planner ...      (over budget: self-healing loop)
compliance -> human_approval                (high value / small overrun / weather risk)
human_approval -> approve  -> finalize
               -> decline  -> declined
               -> revise (new budget) -> compliance   (iterative refinement)
compliance -> finalize | reject
```

## Run it

### Docker (API + web + MongoDB)
```bash
export OPENAI_API_KEY=sk-...
export ADMIN_TOKEN=$(openssl rand -hex 24)
docker compose up --build
# web: http://localhost:3000   api: http://localhost:8001/api/health
```

### Locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r backend/requirements.txt

# CLI
echo "OPENAI_API_KEY=sk-..." > .env
python -m src.app "Plan a wedding in Bangalore for 150 guests, budget 8 lakh, on 2030-12-18"

# API
cd backend && ADMIN_TOKEN=dev uvicorn server:app --port 8001

# frontend (new terminal)
cd frontend && npm install && REACT_APP_BACKEND_URL=http://localhost:8001 npm start
```

## Approving, declining and revising a plan

When compliance needs a person, the plan comes back with `status: "awaiting_approval"`.
Resume it (admin token required):

```bash
curl -X POST localhost:8001/api/plans/$ID/decision -H "X-Admin-Token: $ADMIN_TOKEN" \
     -H 'Content-Type: application/json' -d '{"decision": "approve"}'

# send it back with a lower budget; the optimizer re-plans and you are asked again
curl -X POST localhost:8001/api/plans/$ID/decision -H "X-Admin-Token: $ADMIN_TOKEN" \
     -H 'Content-Type: application/json' -d '{"decision": "revise", "new_budget_inr": 450000}'
```

In the web app the same three choices appear in the approval dialog.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | - | chat + embedding models |
| `RETRIEVAL_MODE` | `hybrid` | `keyword` forces BM25-only retrieval (no embedding calls) |
| `ADMIN_TOKEN` | - | protects approval and admin endpoints |
| `MONGO_URL` | - | plan storage (in-memory when unset) |
| `CHECKPOINT_DB` | `data/checkpoints.sqlite` | durable graph checkpoints |
| `RATE_LIMIT_PER_MINUTE` | 10 | per-IP plan requests |

Tunable policy constants (`src/config.py`): `HUMAN_APPROVAL_COST_INR`, `OPTIMIZER_MAX_ATTEMPTS`,
`MAX_HUMAN_REVISIONS`.

## Tests

```bash
python -m pytest -q          # offline: fake LLM, no API key, no network
```
`tests/test_cases.py` and `backend/tests/backend_test.py` call a real LLM / a live deployment
and are run explicitly.

The vendor catalog (`data/knowledge_base/vendors.json`) is sample data for Bangalore, Mumbai,
Delhi, Pune, Hyderabad and Chennai, not live quotes. "Booked" is a status in this system;
no external booking integration exists.
