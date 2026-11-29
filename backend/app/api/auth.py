"""Authentication API endpoints (JWT via HttpOnly cookie + Bearer token)."""

from fastapi import APIRouter, Depends, Request, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import get_current_user, get_token_payload
from app.models.user import User
from app.redis_client import get_redis
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserSummary
from app.security.jwt import TokenPayload, revoke_token
from app.security.rate_limit import enforce_rate_limit
from app.services.audit_service import record_audit_event
from app.services.auth_service import authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookie(
    response: Response, token: str, max_age: int, settings: Settings
) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
        max_age=max_age,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    response: Response,
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    client_ip = request.client.host if request.client else "unknown"
    await enforce_rate_limit(
        redis,
        bucket="auth_register",
        identifier=client_ip,
        max_requests=settings.rate_limit_auth_requests,
        window_seconds=settings.rate_limit_auth_window_seconds,
    )
    user, token, ttl = await register_user(db, payload)
    _set_auth_cookie(response, token, ttl, settings)
    return AuthResponse(
        user=UserSummary(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            role=user.role,
            status=user.status,
        ),
        access_token=token,
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    client_ip = request.client.host if request.client else "unknown"
    await enforce_rate_limit(
        redis,
        bucket="auth_login",
        identifier=client_ip,
        max_requests=settings.rate_limit_auth_requests,
        window_seconds=settings.rate_limit_auth_window_seconds,
    )
    user, token, ttl = await authenticate_user(db, payload)
    _set_auth_cookie(response, token, ttl, settings)
    return AuthResponse(
        user=UserSummary(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            role=user.role,
            status=user.status,
        ),
        access_token=token,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    token_payload: TokenPayload = Depends(get_token_payload),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> None:
    await revoke_token(redis, token_payload)
    await record_audit_event(
        db,
        action="user.logged_out",
        target_type="user",
        target_id=token_payload.user_id,
        actor_user_id=token_payload.user_id,
    )
    await db.commit()
    response.delete_cookie(key=settings.auth_cookie_name, path="/")


@router.get("/me", response_model=UserSummary)
async def me(current_user: User = Depends(get_current_user)) -> UserSummary:
    return UserSummary(
        id=current_user.id,
        email=current_user.email,
        display_name=current_user.display_name,
        role=current_user.role,
        status=current_user.status,
    )
