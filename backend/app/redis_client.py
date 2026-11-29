"""Async Redis client lifecycle and helper utilities."""

import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import get_settings

logger = logging.getLogger(__name__)

_redis_client: Redis | None = None


async def get_redis() -> Redis:
    """Return or lazily initialize the shared async Redis client.

    In development/test environments, if no local Redis server is reachable on
    the configured URL (or ``REDIS_URL=memory://``), falls back to an in-memory
    FakeRedis instance so rate limiting and JWT revocation remain functional.
    """
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        if settings.redis_url.startswith("memory://") and not settings.is_production:
            import fakeredis.aioredis

            _redis_client = fakeredis.aioredis.FakeRedis(decode_responses=True)
            return _redis_client

        client: Redis = Redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=1.0,
            socket_timeout=2.0,
        )
        if not settings.is_production:
            try:
                await client.ping()
                _redis_client = client
            except (RedisError, OSError) as exc:
                await client.aclose()
                import fakeredis.aioredis

                logger.warning(
                    "Redis unreachable at %s (%s); using in-memory FakeRedis for %s mode.",
                    settings.redis_url,
                    type(exc).__name__,
                    settings.environment,
                )
                _redis_client = fakeredis.aioredis.FakeRedis(decode_responses=True)
        else:
            _redis_client = client
    return _redis_client


def set_redis_client(client: Redis | None) -> None:
    """Override Redis client (primarily for tests)."""
    global _redis_client
    _redis_client = client


async def close_redis() -> None:
    """Close Redis connection pool on application shutdown."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
