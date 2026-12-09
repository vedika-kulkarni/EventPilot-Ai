# What changed (vs. the version you uploaded)

## 1. Real embedding RAG
- `src/tools/retrieval.py` rewritten: hybrid retrieval = OpenAI embeddings (cosine, in-memory
  matrix, cached to `data/knowledge_base/embeddings.npz`) blended 60/40 with the BM25 keyword
  score, plus a city bonus. Falls back to keyword-only with no API key / on any embedding error /
  when `RETRIEVAL_MODE=keyword`.
- `src/agents/venue.py`: retrieves 12 candidates (was 8), logs the retrieval mode, docstring fixed.
- `data/knowledge_base/vendors.json`: 28 -> 64 vendors; added Pune, Hyderabad and Chennai
  (existing Bangalore/Mumbai/Delhi entries untouched, so existing tests keep their expectations).
- `src/tools/weather.py`, `frontend` (Wizard, PromptForm, ConsumerFooter): the three new cities.

## 2. Human-driven budget refinement (approve / decline / revise)
- `src/graph.py`: `human_approval_node` accepts `{"decision": "revise", "new_budget_inr": N}`;
  new edge `human_approval -> compliance`; a revised plan always goes back to a human.
- `src/state.py`, `src/config.py`: `revision_count`, `revision_history`, `MAX_HUMAN_REVISIONS = 3`.
- `src/agents/optimizer.py`: keeps the very first `original_total_inr` across revisions.
- `src/exporters.py`, `src/formatting.py`, `src/runner.py` (CLI): carry/show the new fields.
- `backend/server.py`: `DecisionRequest.new_budget_inr`; `revise` handling, 422/409 validation.
- `frontend`: `api.decide(planId, decision, newBudget)`, `AdminDashboard.handleDecide`,
  `HitlModal` with a budget input, Revise button, revisions-left counter and history.

## 3. Tests and docs
- `tests/conftest.py` (keyword retrieval by default), new tests in `tests/test_offline.py`
  (revise loop, cap, invalid revise, re-ask after revise, hybrid + fallback retrieval) and
  `tests/test_api.py` (revise over the API, 409 limit, restart durability).
- `README.md` written (it was empty), `docs/ARCHITECTURE.md` updated, `.gitignore` added,
  `langgraph-checkpoint-sqlite` added to the root `requirements.txt`.
