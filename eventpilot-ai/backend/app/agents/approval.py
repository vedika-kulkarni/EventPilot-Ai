"""Human-in-the-loop gate. `interrupt()` pauses the graph; the durable checkpoint
(SQLite) holds the state until the human resumes it via the API - even across restarts."""
from langgraph.types import interrupt

from . import log


def human_approval(state: dict) -> dict:
    reply = interrupt({"type": "approval_request", "proposal": state["proposal"]})
    decision = reply.get("decision", "reject")
    update: dict = {"decision": decision}

    if decision == "revise":
        update["budget"] = reply.get("new_budget") or state["budget"]
        update["excluded"] = sorted(set(state.get("excluded", [])) | set(reply.get("excluded_vendor_ids", [])))
        update["revision"] = state.get("revision", 0) + 1
        update["status"] = "revising"
        update["trace"] = log("human", f"Requested revision: budget ${update['budget']:,.0f}, excluded {len(update['excluded'])} vendor(s).")
    elif decision == "approve":
        update["trace"] = log("human", "Approved the plan.")
    else:
        update["status"] = "rejected"
        update["trace"] = log("human", "Rejected the plan.")
    return update
