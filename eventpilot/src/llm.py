"""Chat model + a resilient structured-output call.

Agents only call `structured(...)`, so tests can swap it for a fake and the
provider can change here without touching any agent.
"""
from __future__ import annotations

import random
import time
from functools import lru_cache

from .config import settings

_sleep = time.sleep  # replaced in tests


class LLMUnavailable(RuntimeError):
    """No API key, bad key, or the model kept failing."""


@lru_cache(maxsize=1)
def chat_model():
    if not settings.OPENAI_API_KEY:
        raise LLMUnavailable("OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.")
    from langchain_openai import ChatOpenAI

    kw = dict(model=settings.CHAT_MODEL, temperature=0, api_key=settings.OPENAI_API_KEY, timeout=60, max_retries=1)
    if settings.OPENAI_BASE_URL:
        kw["base_url"] = settings.OPENAI_BASE_URL
    return ChatOpenAI(**kw)


def structured(schema, messages, agent: str):
    """Ask the model for a `schema` object. Retries with backoff on any failure
    except an auth error, which fails fast."""
    runnable = chat_model().with_structured_output(schema)
    last: Exception | None = None
    for attempt in range(1, settings.LLM_MAX_ATTEMPTS + 1):
        try:
            out = runnable.invoke(messages)
            if out is not None:
                return out
            last = RuntimeError(f"{agent}: empty structured output")
        except Exception as e:  # noqa: BLE001
            if type(e).__name__ in ("AuthenticationError", "PermissionDeniedError"):
                raise LLMUnavailable(f"{agent}: the API key was rejected") from e
            last = e
        if attempt < settings.LLM_MAX_ATTEMPTS:
            _sleep(min(8.0, 0.5 * 2 ** (attempt - 1)) + random.uniform(0, 0.25))
    raise LLMUnavailable(f"{agent}: model call failed: {last}")


@lru_cache(maxsize=1)
def embeddings():
    from langchain_openai import OpenAIEmbeddings

    kw = dict(model=settings.EMBED_MODEL, api_key=settings.OPENAI_API_KEY)
    if settings.OPENAI_BASE_URL:
        kw["base_url"] = settings.OPENAI_BASE_URL
    return OpenAIEmbeddings(**kw)
