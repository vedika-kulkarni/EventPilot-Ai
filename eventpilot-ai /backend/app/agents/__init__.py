from datetime import datetime, timezone


def log(agent: str, message: str) -> list[dict]:
    """Return a one-item trace list (merged into state via an additive reducer)."""
    return [{"agent": agent, "message": message, "ts": datetime.now(timezone.utc).isoformat()}]
