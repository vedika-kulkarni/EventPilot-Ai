"""Shared test setup.

Retrieval defaults to keyword-only in tests so nothing ever calls OpenAI, even
on a machine whose .env has a real API key. Tests that exercise the hybrid
(embedding) path switch it on with fake embeddings.
"""
import pytest


@pytest.fixture(autouse=True)
def _keyword_retrieval(monkeypatch):
    from src.tools import retrieval

    monkeypatch.setenv("RETRIEVAL_MODE", "keyword")
    retrieval._vectors.cache_clear()
    yield
    retrieval._vectors.cache_clear()
