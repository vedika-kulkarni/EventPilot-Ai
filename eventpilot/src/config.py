"""Settings read from environment variables (see .env.example)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "")
    CHAT_MODEL: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    EMBED_MODEL: str = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")
    LLM_MAX_ATTEMPTS: int = _int("LLM_MAX_ATTEMPTS", 3)
    OPTIMIZER_MAX_ATTEMPTS: int = _int("OPTIMIZER_MAX_ATTEMPTS", 4)
    # policy: plans at or above this total, or any overspend, need a human
    APPROVAL_THRESHOLD_INR: int = _int("APPROVAL_THRESHOLD_INR", 200_000)
    HARD_OVERSPEND_PCT: int = _int("HARD_OVERSPEND_PCT", 25)
    # backend
    MONGO_URL: str = os.getenv("MONGO_URL", "")
    DB_NAME: str = os.getenv("DB_NAME", "festa")
    ADMIN_TOKEN: str = os.getenv("ADMIN_TOKEN", "")
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")
    RATE_LIMIT_PER_MINUTE: int = _int("RATE_LIMIT_PER_MINUTE", 10)
    RUN_TIMEOUT_SECONDS: int = _int("RUN_TIMEOUT_SECONDS", 120)


settings = Settings()
