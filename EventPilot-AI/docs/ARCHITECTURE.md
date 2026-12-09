# Architecture

EventPilot AI is a LangGraph state machine. One shared state dict flows through
six specialist agents; conditional edges decide what runs next; a human-approval
node can pause the whole graph.

```mermaid
graph TD
    S([START]) --> intake
    intake -- valid --> research
    intake -. unsafe/invalid .-> refuse
    research -- venue found --> planner
    research -. none fits .-> reject
    planner --> insights --> compliance
    compliance -. over budget .-> optimizer
    optimizer -. cheaper mix .-> planner
    optimizer -. nothing cheaper .-> compliance
    compliance -. hard violation .-> reject
    compliance -- within policy --> finalize
    compliance -. high impact .-> human_approval
    human_approval -- approve --> finalize
    human_approval -. decline .-> declined
    human_approval -. revise budget .-> compliance
```

## Shared state (`src/state.py`)
`PlannerState` holds each agent's typed output (`requirements`, `shortlist`,
`plan`, `insights`, `compliance`), the optimizer loop fields (`optimizer_attempts`,
`optimization_log`, `optimizer_stuck`, `original_total_inr`), the human revision
fields (`revision_count`, `revision_history`), the outcome
(`status`, `human_decision`, `final_message`) and an append-only `log` (reducer
`operator.add`). Agents return partial updates; LangGraph merges them.

## Structured handoffs (`src/schemas.py`)
Every LLM-backed agent returns a Pydantic model (`EventRequirements`,
`VendorShortlist`, `EventPlan`, `ComplianceResult`). `src/llm.py::invoke_structured`
validates output and retries with backoff on schema errors, timeouts, rate limits and 5xx.

## RAG and tools
- **Retrieval** (`src/tools/retrieval.py`): hybrid search over
  `data/knowledge_base/vendors.json` (64 vendors, 6 cities). Every vendor is embedded
  with OpenAI `text-embedding-3-small` into an in-memory, unit-normalised matrix
  (cached in `data/knowledge_base/embeddings.npz` and rebuilt whenever the catalog or
  model changes). A query is scored by cosine similarity (weight 0.6) blended with a
  BM25-style keyword score (weight 0.4), plus a bonus for vendors in the named city.
  The Venue agent retrieves 12 candidates and the model picks from them. If embeddings
  are unavailable (no API key, network error, `RETRIEVAL_MODE=keyword`) it falls back to
  keyword-only. Prices always come from catalog data, never from the model.
  The catalog is sample data, not verified live quotes.
- **Tools**: budget calculator, availability check, weather climatology, date
  parsing, checklist builder, package builder. The Insights and Compliance agents
  are deterministic (no LLM), so health scores and policy decisions are reproducible.

## Conditional routing and the self-healing loop
`compliance` returns approve / escalate / reject / optimize. When the only problem
is cost, `optimizer` swaps vendors greedily (respecting capacity, date and diet) or
drops unrequested extras, records the pre-optimization total once, and routes back to
`planner → insights → compliance`. `OPTIMIZER_MAX_ATTEMPTS` bounds the loop; if nothing
cheaper exists the plan goes to a human.

## Human approval and budget revision
`human_approval` calls LangGraph `interrupt()`. State is checkpointed to SQLite
(`CHECKPOINT_DB`), so a restart does not lose pending plans. `POST /api/plans/{id}/decision`
(admin token required) resumes the graph with one of:

- `{"decision": "approve"}` -> `finalize`
- `{"decision": "decline"}` -> `declined`
- `{"decision": "revise", "new_budget_inr": 450000}` -> the budget in `requirements` is
  rewritten, the optimizer attempt counter resets, and the graph re-enters `compliance`.
  If the plan is now over budget the optimizer re-runs (`optimizer -> planner -> insights
  -> compliance`); either way the person is asked again, so a revised plan is never
  booked without a second explicit OK. Revisions are capped by `MAX_HUMAN_REVISIONS`
  (default 3) and recorded in `revision_history`.

Only `finalize` marks a plan booked, and it is unreachable without policy approval or an
explicit human approve.
No external booking integration exists; "booked" is a status in this system.

## API layer (`backend/`)
FastAPI with admin auth (constant-time token compare), per-IP rate limits, concurrency
cap and run timeout, idempotency keys, SSE streaming (`/api/plans/stream`), request IDs,
JSON logs, Prometheus metrics (`/api/metrics`), readiness (`/api/ready`), and MongoDB
storage with an in-memory fallback. Guardrails (`src/guardrails.py`) block prompt injection
before any LLM call and redact PII before traces are written.
