"""JWT token creation, verification, and Redis-backed revocation."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from redis.asyncio import Redis

from app.config import get_settings

REVOKED_JTI_PREFIX = "resolveai:revoked_jti:"


@dataclass(frozen=True)
class TokenPayload:
    user_id: uuid.UUID
    jti: str
    exp: datetime


def create_access_token(user_id: uuid.UUID) -> tuple[str, str, int]:
    """Create a signed HS256 JWT access token.

    Returns (encoded_jwt, jti, ttl_seconds).
    """
    settings = get_settings()
    now = datetime.now(UTC)
    ttl_seconds = settings.jwt_access_token_expire_minutes * 60
    exp = now + timedelta(seconds=ttl_seconds)
    jti = uuid.uuid4().hex

    payload = {
        "sub": str(user_id),
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "type": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, jti, ttl_seconds


def decode_access_token(token: str) -> TokenPayload:
    """Decode and validate a signed JWT access token."""
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "jti", "exp", "type"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return TokenPayload(
        user_id=uuid.UUID(payload["sub"]),
        jti=str(payload["jti"]),
        exp=datetime.fromtimestamp(int(payload["exp"]), tz=UTC),
    )


async def revoke_token(redis: Redis, token_payload: TokenPayload) -> None:
    """Store token JTI in Redis blocklist until token expiration."""
    remaining = int((token_payload.exp - datetime.now(UTC)).total_seconds())
    ttl = max(remaining, 1)
    await redis.set(f"{REVOKED_JTI_PREFIX}{token_payload.jti}", "1", ex=ttl)


async def is_token_revoked(redis: Redis, jti: str) -> bool:
    """Return True if a token JTI has been revoked."""
    exists = await redis.get(f"{REVOKED_JTI_PREFIX}{jti}")
    return exists is not None
