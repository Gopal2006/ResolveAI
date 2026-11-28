"""Embedding provider factory."""

from app.ai.embeddings.base import EmbeddingProvider
from app.ai.embeddings.sentence_transformer import SentenceTransformerEmbeddingProvider

_embedding_override: EmbeddingProvider | None = None
_embedding_singleton: SentenceTransformerEmbeddingProvider | None = None


def set_embedding_provider(provider: EmbeddingProvider | None) -> None:
    """Override embedding provider (used in tests)."""
    global _embedding_override
    _embedding_override = provider


def get_embedding_provider() -> EmbeddingProvider:
    """Return configured Sentence Transformer embedding provider."""
    if _embedding_override is not None:
        return _embedding_override
    global _embedding_singleton
    if _embedding_singleton is None:
        _embedding_singleton = SentenceTransformerEmbeddingProvider()
    return _embedding_singleton
