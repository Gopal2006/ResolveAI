"""Shared FastAPI dependencies for authentication, DB, Redis, and storage."""

from collections.abc import Callable, Coroutine
from typing import Any

import jwt
from fastapi import Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.middleware.error_handler import AppError
from app.models.user import User
from app.redis_client import get_redis
from app.security.jwt import TokenPayload, decode_access_token, is_token_revoked
from app.storage import get_storage_provider
from app.storage.base import StorageProvider

bearer_scheme = HTTPBearer(auto_error=False)


def _extract_raw_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
    settings: Settings,
) -> str | None:
    if credentials is not None and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    cookie_token = request.cookies.get(settings.auth_cookie_name)
    if cookie_token:
        return cookie_token
    return None


async def get_token_payload(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> TokenPayload:
    """Extract and validate JWT from Bearer header or HttpOnly cookie."""
    raw_token = _extract_raw_token(request, credentials, settings)
    if not raw_token:
        raise AppError(
            code="UNAUTHENTICATED",
            message="Authentication is required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        payload = decode_access_token(raw_token)
    except jwt.ExpiredSignatureError as exc:
        raise AppError(
            code="TOKEN_EXPIRED",
            message="Your session has expired. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise AppError(
            code="INVALID_TOKEN",
            message="Invalid authentication credentials.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    if await is_token_revoked(redis, payload.jti):
        raise AppError(
            code="TOKEN_REVOKED",
            message="This session has been signed out. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    return payload


async def get_current_user(
    token_payload: TokenPayload = Depends(get_token_payload),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Load and verify the currently authenticated active user."""
    result = await db.execute(select(User).where(User.id == token_payload.user_id))
    user = result.scalar_one_or_none()
    if user is None or user.status != "active":
        raise AppError(
            code="UNAUTHENTICATED",
            message="Authentication credentials are no longer valid.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return user


def require_roles(
    *allowed_roles: str,
) -> Callable[..., Coroutine[Any, Any, User]]:
    """Dependency factory enforcing role-based access control (RBAC)."""

    async def _role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise AppError(
                code="INSUFFICIENT_PERMISSIONS",
                message="You do not have permission to perform this action.",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        return current_user

    return _role_checker


def get_storage() -> StorageProvider:
    """Dependency returning the configured object storage provider."""
    return get_storage_provider()
