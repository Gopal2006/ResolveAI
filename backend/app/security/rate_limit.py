"""Redis-backed sliding-window rate limiter."""

import time
import uuid

from fastapi import status
from redis.asyncio import Redis

from app.middleware.error_handler import AppError


async def enforce_rate_limit(
    redis: Redis,
    *,
    bucket: str,
    identifier: str,
    max_requests: int,
    window_seconds: int,
) -> None:
    """Enforce a Redis sliding-window rate limit or raise 429 RATE_LIMITED."""
    now = time.time()
    window_start = now - window_seconds
    key = f"resolveai:ratelimit:{bucket}:{identifier}"
    member = f"{now:.6f}:{uuid.uuid4().hex[:8]}"

    pipe = redis.pipeline()
    pipe.zremrangebyscore(key, "-inf", window_start)
    pipe.zcard(key)
    pipe.zadd(key, {member: now})
    pipe.expire(key, window_seconds + 1)
    results = await pipe.execute()

    current_count = int(results[1])
    if current_count >= max_requests:
        raise AppError(
            code="RATE_LIMITED",
            message="Too many requests. Please wait before trying again.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
