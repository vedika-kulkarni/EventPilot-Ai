# EventPilot-Ai

Describe an event in one sentence. Five agents turn it into a costed, weather-checked plan,
trim it themselves if it is over budget, and wait for the host's approval before anything is
"booked". Guests then RSVP from a shared link.

Built on the same stack as Gatherly: **LangGraph + OpenAI + FastAPI + MongoDB** on the back,
**React (CRA) + Tailwind + Framer Motion + Radix** on the front, Docker Compose to run it all.

## How it works

```
intake -> venue (RAG) -> planner -> insights -> compliance
                           ^                       |  over budget
                           +---- optimizer <-------+
                                                   |  needs a person
                                              human_approval -> booked / declined
```

| Agent | Uses an LLM? | Job |
|---|---|---|
| intake | yes | Plain text to structured requirements; refuses unsafe, vague or past-date requests |
| venue | yes (selection only) | Filters the catalog (city, capacity, diet, date), ranks by embeddings, model picks; names and prices are overwritten from the catalog |
| planner | yes (timeline text only) | Run of show and summary; budget is computed by code |
| insights | no | Weather risk, countdown checklist, Lean/Balanced/Luxe packages, 0-100 health score |
| compliance | no | Capacity, budget and weather rules decide: auto-approve, ask a human, or reject |
| optimizer | no | Applies the biggest valid saving (cheaper vendor, then drop an extra), loops back through planner |

The model never supplies a number. Safety and money decisions are plain code.

## Run it

```bash
# backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add OPENAI_API_KEY
uvicorn backend.server:app --port 8001 --reload

# frontend (new terminal)
cd frontend && npm install
REACT_APP_BACKEND_URL=http://localhost:8001 npm start
```

Or everything at once: `docker compose up --build` (needs `OPENAI_API_KEY` and `ADMIN_TOKEN`).

Tests need no API key or database: `python -m pytest -q` (17 tests, fake LLM).

## API

| Route | Purpose |
|---|---|
| `POST /api/plans` | Create a plan. Send `Idempotency-Key` to make retries safe. Returns a one-time `host_key`. |
| `POST /api/plans/stream` | Same, as Server-Sent Events: a `step` per agent, then `done` |
| `GET /api/plans/{id}` | Plan, without the host key or guest names |
| `POST /api/plans/{id}/decision` | Approve or decline. Needs `X-Host-Key` (or `X-Admin-Token`) |
| `GET /api/plans/{id}/export.ics`, `export.md`, `invite.ics` | Host calendar, Markdown, guest calendar (no costs) |
| `GET /api/plans/{id}/invite`, `POST .../rsvp` | Guest page data and RSVPs (a repeat reply updates, not duplicates) |
| `GET /api/plans`, `DELETE /api/plans/{id}` | Admin only (`X-Admin-Token`) |

Also: per-IP rate limiting (429 + Retry-After), a cap of 4 concurrent runs, PII redaction of stored
requests, prompt-injection refusal before any LLM call.

## Make it yours

- **Catalog:** edit `data/vendors.json` (50 vendors, 4 cities). Add a city and it just works.
- **Policy:** thresholds live in `src/config.py`; rules in `agents.compliance`.
- **Weather:** `RAIN` table in `src/tools.py`.
- **Look:** colours and fonts in `frontend/tailwind.config.js`; the ticket shape is in `index.css`.

## Known limits

- Without `MONGO_URL` plans live in memory and the paused-for-approval state is lost on restart.
  The graph uses an in-memory checkpointer; swap in `langgraph-checkpoint-sqlite` in `src/graph.py`
  for approvals that survive restarts.
- The real-LLM path (`src/llm.py`) is covered by a fake in tests, not by live calls.
- Vendor availability is a static `booked_dates` list, not a live booking API.
