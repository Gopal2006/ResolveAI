"""Sentence Transformers embedding provider."""

import asyncio
from typing import Any

from app.ai.embeddings.base import EmbeddingProvider
from app.config import get_settings


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Local Sentence Transformers embedder running off the event loop."""

    def __init__(self, model_name: str | None = None, dimensions: int | None = None) -> None:
        settings = get_settings()
        self.model_name = model_name or settings.embedding_model
        self.dimensions = dimensions or settings.embedding_dimensions
        self._model: Any | None = None

    def _get_model(self) -> Any:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
            detected_dim = self._model.get_sentence_embedding_dimension()
            if detected_dim is not None:
                self.dimensions = int(detected_dim)
        return self._model

    def _encode_sync(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._get_model()
        vectors = model.encode(texts, normalize_embeddings=True)
        return [[float(x) for x in vec] for vec in vectors]

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return await asyncio.to_thread(self._encode_sync, texts)

    async def embed_query(self, query: str) -> list[float]:
        result = await self.embed_texts([query])
        return result[0]
