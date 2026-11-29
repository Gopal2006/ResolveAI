"""Redis-backed sliding-window rate limiter with standard rate-limit headers."""

import time
import uuid
from dataclasses import dataclass

from fastapi import status
from redis.asyncio import Redis

from app.middleware.error_handler import AppError


@dataclass(frozen=True)
class RateLimitResult:
    """Rate limit evaluation metadata for response headers."""

    limit: int
    remaining: int
    reset_at: int


async def enforce_rate_limit(
    redis: Redis,
    *,
    bucket: str,
    identifier: str,
    max_requests: int,
    window_seconds: int,
) -> RateLimitResult:
    """Enforce a Redis sliding-window rate limit or raise 429 RATE_LIMITED."""
    now = time.time()
    window_start = now - window_seconds
    reset_at = int(now + window_seconds)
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
            details=[
                {
                    "bucket": bucket,
                    "limit": max_requests,
                    "retry_after_seconds": window_seconds,
                }
            ],
        )

    remaining = max(0, max_requests - (current_count + 1))
    return RateLimitResult(limit=max_requests, remaining=remaining, reset_at=reset_at)
