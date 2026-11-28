"""Tests for JWT authentication, expiry, disabled accounts, password hashing, and JTI revocation."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.user import User
from app.security.jwt import create_access_token, decode_access_token
from app.security.password import hash_password, verify_password


def test_bcrypt_password_hashing_and_verification() -> None:
    hashed = hash_password("SecurePass99")
    assert hashed != "SecurePass99"
    assert hashed.startswith("$2")
    assert verify_password("SecurePass99", hashed) is True
    assert verify_password("WrongPass99", hashed) is False
    assert verify_password("SecurePass99", "not-a-valid-hash") is False


def test_jwt_create_decode_and_tamper_rejection() -> None:
    user_id = uuid.uuid4()
    token, jti, ttl = create_access_token(user_id)
    assert ttl > 0
    payload = decode_access_token(token)
    assert payload.user_id == user_id
    assert payload.jti == jti

    # Tampered signature fails
    tampered = token[:-4] + "abcd"
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(tampered)

    # Wrong token type fails
    settings = get_settings()
    wrong_type = jwt.encode(
        {
            "sub": str(user_id),
            "jti": "x",
            "exp": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp()),
            "type": "refresh",
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(wrong_type)


@pytest.mark.asyncio
async def test_register_login_me_and_logout_revocation(client: AsyncClient) -> None:
    bad_pw = await client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "weak", "display_name": "Test"},
    )
    assert bad_pw.status_code == 422
    assert bad_pw.json()["error"]["code"] == "VALIDATION_ERROR"

    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "consumer@example.com",
            "password": "Password123",
            "display_name": "Aarav Sharma",
        },
    )
    assert reg.status_code == 201
    body = reg.json()
    assert body["user"]["email"] == "consumer@example.com"
    assert body["token_type"] == "bearer"
    token = body["access_token"]

    dup = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "CONSUMER@example.com",  # case-insensitive duplicate check
            "password": "Password123",
            "display_name": "Duplicate",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"

    me_cookie = await client.get("/api/v1/auth/me")
    assert me_cookie.status_code == 200
    assert me_cookie.json()["email"] == "consumer@example.com"

    me_bearer = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_bearer.status_code == 200

    logout_resp = await client.post(
        "/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"}
    )
    assert logout_resp.status_code == 204

    revoked_resp = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert revoked_resp.status_code == 401
    assert revoked_resp.json()["error"]["code"] == "TOKEN_REVOKED"

    # Cookie was also cleared & token revoked
    revoked_cookie = await client.get("/api/v1/auth/me")
    assert revoked_cookie.status_code == 401

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "consumer@example.com", "password": "Password123"},
    )
    assert login_resp.status_code == 200
    fresh_token = login_resp.json()["access_token"]
    assert fresh_token != token

    me_fresh = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {fresh_token}"}
    )
    assert me_fresh.status_code == 200


@pytest.mark.asyncio
async def test_expired_jwt_wrong_password_and_disabled_account(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "status@example.com", "password": "Password123"},
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]

    # Wrong password returns 401
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "status@example.com", "password": "WrongPassword1"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "INVALID_CREDENTIALS"

    # Expired JWT returns 401 TOKEN_EXPIRED
    settings = get_settings()
    expired_token = jwt.encode(
        {
            "sub": user_id,
            "jti": "expired-jti",
            "exp": int((datetime.now(UTC) - timedelta(minutes=5)).timestamp()),
            "type": "access",
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    exp_resp = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert exp_resp.status_code == 401
    assert exp_resp.json()["error"]["code"] == "TOKEN_EXPIRED"

    # Disabled account cannot log in or use existing token
    user = (
        await db_session.execute(select(User).where(User.id == uuid.UUID(user_id)))
    ).scalar_one()
    user.status = "disabled"
    await db_session.commit()

    disabled_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "status@example.com", "password": "Password123"},
    )
    assert disabled_login.status_code == 403
    assert disabled_login.json()["error"]["code"] == "ACCOUNT_DISABLED"

    me_disabled = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {reg.json()['access_token']}"}
    )
    assert me_disabled.status_code == 401
