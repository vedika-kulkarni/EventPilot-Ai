# EventPilot AI – Multi-Agent Event Planning System

A multi-agent system that turns a short event brief into a vendor-backed, budget-checked plan and itinerary — with a human approving the result before anything is finalized.

**Stack:** Python · LangGraph · FastAPI · React · Tailwind CSS · Docker

## Highlights
- **Six specialized agents** coordinated by a LangGraph state machine: Planner, Venue, Catering, Experience (entertainment + decor), Budget Optimizer, Itinerary.
- **Retrieval-augmented vendor discovery** – TF-IDF retrieval over a vendor knowledge base with hard constraints (city, venue capacity) and a relevance + rating score. Swappable for a vector DB.
- **Conditional agent routing** – the Planner inspects services and free-text preferences and only routes to the agents that are needed.
- **Budget optimization** – greedy swap algorithm that downgrades where it saves the most per relevance lost, then upgrades with any slack.
- **Human-in-the-loop with durable checkpoints** – the graph pauses with `interrupt()`; state is persisted in SQLite, so approval can happen minutes or days later, even after a server restart.
- **Iterative refinement** – the human can raise/lower the budget and exclude vendors; the optimizer re-runs until the plan is approved.
- **React + Tailwind frontend** calling the FastAPI backend.

## Architecture

```mermaid
flowchart LR
  S([Start]) --> P[Planner]
  P -- needs venue --> V[Venue]
  P -- needs catering --> C[Catering]
  P -- needs entertainment/decor --> E[Experience]
  V --> C --> E
  V --> B
  C --> B
  E --> B[Budget Optimizer]
  B --> H{{Human approval<br/>interrupt + checkpoint}}
  H -- revise --> B
  H -- approve --> I[Itinerary]
  H -- reject --> X([End])
  I --> X
```

## Quick start (Docker)
```bash
cp .env.example .env        # optional: add OPENAI_API_KEY for LLM-written summaries
docker compose up --build
```
- App: http://localhost:3000
- API docs: http://localhost:8000/docs

The app works **without** an API key (deterministic text). With `OPENAI_API_KEY` set, the rationale and summary are LLM-generated.

## Run locally
```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000

# frontend (new terminal)
cd frontend
npm install && npm run dev             # http://localhost:5173 (proxies /api)

# tests
cd backend && pytest
```

## API
| Method | Path | Description |
|---|---|---|
| POST | `/api/plans` | Submit a brief; runs agents until the approval gate |
| GET | `/api/plans/{id}` | Current state (resumable from the checkpoint) |
| POST | `/api/plans/{id}/decision` | `{"decision": "approve" \| "revise" \| "reject", "new_budget": 20000, "excluded_vendor_ids": ["ven-chi-1"]}` |
| GET | `/api/meta` | Cities and event types |

## Project structure
```
backend/app/
  agents/      planner, venue, catering, experience, budget, approval, itinerary
  rag/         vendors.json + TF-IDF retriever
  graph.py     LangGraph wiring + conditional routing
  main.py      FastAPI + SQLite checkpointer
  tests/       pytest (interrupt, revision loop, routing)
frontend/src/  React + Tailwind UI
```

## Extending
- Replace `rag/retriever.py` with embeddings + Chroma/pgvector.
- Replace `vendors.json` with a live vendor API.
- Swap SQLite for `langgraph-checkpoint-postgres` in production.
- Add auth and a plan list endpoint to manage many events per user.
