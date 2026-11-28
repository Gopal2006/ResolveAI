"""Abstract embedding provider interface."""

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Vendor-neutral text embedding provider."""

    model_name: str
    dimensions: int

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of document passages."""

    @abstractmethod
    async def embed_query(self, query: str) -> list[float]:
        """Embed a single retrieval query."""
