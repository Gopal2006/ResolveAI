"""LLM provider factory."""

from app.ai.llm.base import LLMProvider
from app.ai.llm.groq_provider import GroqLLMProvider

_llm_override: LLMProvider | None = None


def set_llm_provider(provider: LLMProvider | None) -> None:
    """Override LLM provider (primarily for unit tests)."""
    global _llm_override
    _llm_override = provider


def get_llm_provider() -> LLMProvider:
    """Return active LLM provider."""
    if _llm_override is not None:
        return _llm_override
    return GroqLLMProvider()
