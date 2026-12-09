"""Optional LLM access. Everything degrades gracefully to deterministic text."""
import os


def llm_text(prompt: str) -> str | None:
    if not os.getenv("OPENAI_API_KEY"):
        return None
    try:
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=0.3)
        return model.invoke(prompt).content
    except Exception:
        return None
