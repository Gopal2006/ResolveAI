"""Authentication service handling registration, login, and consent."""

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.error_handler import AppError
from app.models.user import Consent, User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.security.jwt import create_access_token
from app.security.password import hash_password, verify_password
from app.services.audit_service import record_audit_event

DEFAULT_CONSENT_VERSION = "2026-11-28-v1"


async def register_user(
    db: AsyncSession, payload: RegisterRequest
) -> tuple[User, str, int]:
    """Register a new user, record processing consent, and issue a JWT."""
    normalized_email = payload.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none() is not None:
        raise AppError(
            code="EMAIL_ALREADY_REGISTERED",
            message="An account with this email address already exists.",
            status_code=status.HTTP_409_CONFLICT,
        )

    display_name = (payload.display_name or "").strip()
    if len(display_name) < 2:
        local_part = normalized_email.split("@", 1)[0]
        display_name = local_part[:120] if len(local_part) >= 2 else "Consumer User"

    user = User(
        email=normalized_email,
        display_name=display_name,
        password_hash=hash_password(payload.password),
        status="active",
    )
    db.add(user)
    await db.flush()

    db.add(
        Consent(
            user_id=user.id,
            purpose="case_processing_and_ai_analysis",
            notice_version=DEFAULT_CONSENT_VERSION,
        )
    )
    await record_audit_event(
        db,
        action="user.registered",
        target_type="user",
        target_id=user.id,
        actor_user_id=user.id,
    )
    await db.commit()
    await db.refresh(user)

    token, _, ttl_seconds = create_access_token(user.id)
    return user, token, ttl_seconds


async def authenticate_user(
    db: AsyncSession, payload: LoginRequest
) -> tuple[User, str, int]:
    """Verify credentials and issue a signed JWT."""
    normalized_email = payload.email.strip().lower()
    result = await db.execute(select(User).where(User.email == normalized_email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if user.status != "active":
        raise AppError(
            code="ACCOUNT_DISABLED",
            message="This account is not active.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    await record_audit_event(
        db,
        action="user.logged_in",
        target_type="user",
        target_id=user.id,
        actor_user_id=user.id,
    )
    await db.commit()

    token, _, ttl_seconds = create_access_token(user.id)
    return user, token, ttl_seconds
