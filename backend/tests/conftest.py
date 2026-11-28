"""Shared pytest fixtures for ResolveAI backend tests."""

import hashlib
import math
import uuid
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import fakeredis.aioredis
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai.embeddings import set_embedding_provider
from app.ai.embeddings.base import EmbeddingProvider
from app.ai.llm import set_llm_provider
from app.ai.llm.base import LLMProvider, LLMResponse, TokenUsage
from app.database import get_db, get_session_factory, set_session_factory
from app.jobs.dispatcher import set_arq_pool
from app.main import app
from app.models import Base
from app.redis_client import get_redis, set_redis_client
from app.storage import set_storage_provider
from app.storage.local import LocalStorageProvider


class FakeArqPool:
    """In-memory capture of arq job enqueues."""

    def __init__(self) -> None:
        self.enqueued: list[tuple[str, tuple[Any, ...], str | None]] = []

    async def enqueue_job(
        self, task_name: str, *args: Any, _job_id: str | None = None
    ) -> None:
        self.enqueued.append((task_name, args, _job_id))


class DeterministicEmbeddingProvider(EmbeddingProvider):
    """Fast 384-dim deterministic embedding provider for offline/unit tests."""

    model_name = "test-deterministic-384"
    dimensions = 384

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        for word in text.lower().split():
            digest = hashlib.sha256(word.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "big") % self.dimensions
            vec[idx] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    async def embed_query(self, query: str) -> list[float]:
        return self._embed_one(query)


class FakeLLMProvider(LLMProvider):
    """Configurable mock LLM provider for deterministic pipeline tests."""

    provider_name = "groq_mock"

    def __init__(self, responder: Any = None) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []

    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        model: str | None = None,
    ) -> LLMResponse:
        self.calls.append(
            {
                "messages": messages,
                "response_schema": response_schema,
                "temperature": temperature,
                "model": model,
            }
        )
        if callable(self.responder):
            return self.responder(messages=messages, response_schema=response_schema)

        parsed = response_schema() if response_schema is not None else None
        content = parsed.model_dump_json() if parsed is not None else "Draft body [PLACEHOLDER]."
        return LLMResponse(
            content=content,
            parsed=parsed,
            model="llama-3.3-70b-versatile",
            provider=self.provider_name,
            usage=TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150),
            latency_ms=42,
        )


@pytest_asyncio.fixture()
async def db_session(tmp_path: Path) -> AsyncGenerator[AsyncSession, None]:
    db_file = tmp_path / "test_resolveai.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    set_session_factory(factory)
    async with factory() as session:
        yield session

    set_session_factory(None)
    await engine.dispose()


@pytest_asyncio.fixture()
async def fake_redis() -> AsyncGenerator[fakeredis.aioredis.FakeRedis, None]:
    client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    set_redis_client(client)
    yield client
    await client.aclose()
    set_redis_client(None)


@pytest.fixture()
def fake_arq() -> Any:
    pool = FakeArqPool()
    set_arq_pool(pool)
    yield pool
    set_arq_pool(None)


@pytest.fixture()
def local_storage(tmp_path: Path) -> Any:
    provider = LocalStorageProvider(tmp_path / "storage")
    set_storage_provider(provider)
    yield provider
    set_storage_provider(None)


@pytest.fixture(autouse=True)
def default_ai_fakes() -> Any:
    set_embedding_provider(DeterministicEmbeddingProvider())
    set_llm_provider(FakeLLMProvider())
    yield
    set_embedding_provider(None)
    set_llm_provider(None)


@pytest_asyncio.fixture()
async def client(
    db_session: AsyncSession,
    fake_redis: fakeredis.aioredis.FakeRedis,
    fake_arq: FakeArqPool,
    local_storage: LocalStorageProvider,
) -> AsyncGenerator[AsyncClient, None]:
    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        factory = get_session_factory()
        async with factory() as session:
            yield session

    async def _override_redis() -> fakeredis.aioredis.FakeRedis:
        return fake_redis

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_redis] = _override_redis

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()


async def register_and_login(
    client: AsyncClient,
    *,
    email: str | None = None,
    password: str = "StrongPass1",
    display_name: str = "Test Consumer",
) -> tuple[dict[str, Any], str]:
    """Helper to register a user and return (response_json, access_token)."""
    addr = email or f"user_{uuid.uuid4().hex[:8]}@example.com"
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": addr, "password": password, "display_name": display_name},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data, data["access_token"]
