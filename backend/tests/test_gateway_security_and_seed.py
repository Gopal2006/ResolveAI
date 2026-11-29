"""Tests for API Gateway security headers, global rate limiting, RBAC, and evaluator seed data."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.seed.demo_data import (
    ADMIN_EMAIL,
    ADMIN_PASSWORD,
    EVALUATOR_EMAIL,
    EVALUATOR_PASSWORD,
    OTHER_USER_EMAIL,
    OTHER_USER_PASSWORD,
    seed_evaluator_demo_data,
)
from app.storage import get_storage_provider
from tests.conftest import DeterministicEmbeddingProvider, register_and_login


@pytest.mark.asyncio
async def test_security_headers_and_global_rate_limit_headers(client: AsyncClient) -> None:
    """Every API Gateway response includes strict security and rate-limit headers."""
    resp = await client.get("/api/v1/cases")
    assert resp.status_code == 401
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert resp.headers.get("Cache-Control") == "no-store"
    assert "X-Request-Id" in resp.headers
    assert int(resp.headers["X-RateLimit-Limit"]) > 0
    assert int(resp.headers["X-RateLimit-Remaining"]) >= 0
    assert int(resp.headers["X-RateLimit-Reset"]) > 0


@pytest.mark.asyncio
async def test_global_rate_limit_enforced_with_429(client: AsyncClient) -> None:
    """Exceeding global API rate limit returns 429 RATE_LIMITED with Retry-After."""
    settings = get_settings()
    original_limit = settings.rate_limit_global_requests
    settings.rate_limit_global_requests = 3
    try:
        for _ in range(3):
            r = await client.get("/api/v1/cases")
            assert r.status_code == 401
        blocked = await client.get("/api/v1/cases")
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "RATE_LIMITED"
        assert "Retry-After" in blocked.headers
        assert blocked.headers.get("X-RateLimit-Remaining") == "0"
    finally:
        settings.rate_limit_global_requests = original_limit


@pytest.mark.asyncio
async def test_rbac_blocks_consumer_and_allows_admin(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Consumer role is denied 403 on admin endpoints; admin role succeeds."""
    _, consumer_token = await register_and_login(client, email="consumer.rbac@example.com")
    consumer_headers = {"Authorization": f"Bearer {consumer_token}"}
    denied = await client.post("/api/v1/legal-sources/seed", headers=consumer_headers)
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "INSUFFICIENT_PERMISSIONS"

    await seed_evaluator_demo_data(
        db_session,
        storage=get_storage_provider(),
        embedding_provider=DeterministicEmbeddingProvider(),
    )

    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    assert admin_login.status_code == 200
    assert admin_login.json()["user"]["role"] == "admin"
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    allowed = await client.post("/api/v1/legal-sources/seed", headers=admin_headers)
    assert allowed.status_code == 200
    assert allowed.json()["seeded_versions"] >= 1


@pytest.mark.asyncio
async def test_evaluator_seed_idempotency_and_full_api_journey(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Seeded demo data is idempotent and fully navigable via real API Gateway endpoints."""
    storage = get_storage_provider()
    embedder = DeterministicEmbeddingProvider()

    first = await seed_evaluator_demo_data(
        db_session, storage=storage, embedding_provider=embedder
    )
    assert first["status"] == "seeded"
    assert first["cases_count"] == 3

    second = await seed_evaluator_demo_data(
        db_session, storage=storage, embedding_provider=embedder
    )
    assert second["status"] == "already_seeded"
    assert second["cases_count"] == 3

    # Log in as evaluator via real auth endpoint
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": EVALUATOR_EMAIL, "password": EVALUATOR_PASSWORD},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify /auth/me
    me_res = await client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["display_name"] == "Priya Sharma"
    assert me_res.json()["role"] == "consumer"

    # List all seeded cases
    cases_res = await client.get("/api/v1/cases", headers=headers)
    assert cases_res.status_code == 200
    items = cases_res.json()["items"]
    assert len(items) == 3

    active_case = next(c for c in items if c["status"] == "active")
    case_id = active_case["id"]

    # Documents
    docs_res = await client.get(f"/api/v1/cases/{case_id}/documents", headers=headers)
    assert docs_res.status_code == 200
    assert len(docs_res.json()) == 3
    assert all(d["status"] == "ready" for d in docs_res.json())

    # Facts + confirm unreviewed fact through real API
    facts_res = await client.get(f"/api/v1/cases/{case_id}/facts", headers=headers)
    assert facts_res.status_code == 200
    facts = facts_res.json()
    assert len(facts) == 5
    unreviewed = next(f for f in facts if f["review_status"] == "unreviewed")
    review_res = await client.patch(
        f"/api/v1/cases/{case_id}/facts/{unreviewed['id']}",
        json={"review_status": "confirmed"},
        headers=headers,
    )
    assert review_res.status_code == 200
    assert review_res.json()["review_status"] == "confirmed"

    # Timeline
    timeline_res = await client.get(f"/api/v1/cases/{case_id}/timeline", headers=headers)
    assert timeline_res.status_code == 200
    assert len(timeline_res.json()) == 4

    # Analyses list + get + citation resolution
    analyses_res = await client.get(f"/api/v1/cases/{case_id}/analyses", headers=headers)
    assert analyses_res.status_code == 200
    analyses = analyses_res.json()
    assert len(analyses) == 1
    assert analyses[0]["status"] == "succeeded"
    assert len(analyses[0]["findings"]) == 4

    legal_finding = next(
        f for f in analyses[0]["findings"] if f["claim_type"] == "legal_information"
    )
    assert len(legal_finding["citations"]) >= 1
    cit_id = legal_finding["citations"][0]["id"]
    cit_res = await client.get(
        f"/api/v1/cases/{case_id}/analyses/{analyses[0]['id']}/citations/{cit_id}",
        headers=headers,
    )
    assert cit_res.status_code == 200
    assert cit_res.json()["verified"] is True

    # Drafts list + edit
    drafts_res = await client.get(f"/api/v1/cases/{case_id}/drafts", headers=headers)
    assert drafts_res.status_code == 200
    drafts = drafts_res.json()
    assert len(drafts) == 2

    # Cross-user isolation check against seeded case
    other_login = await client.post(
        "/api/v1/auth/login",
        json={"email": OTHER_USER_EMAIL, "password": OTHER_USER_PASSWORD},
    )
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
    isolated_res = await client.get(f"/api/v1/cases/{case_id}", headers=other_headers)
    assert isolated_res.status_code == 404


@pytest.mark.asyncio
async def test_case_location_clear_and_in_process_job_fallback(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Clearing location with null clears state/city, and memory:// Redis dispatches in-process."""
    import uuid

    from app.jobs.dispatcher import enqueue_job, set_arq_pool
    from app.models.job import ProcessingJob

    _, token = await register_and_login(client, email="regression.bugs@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    created = await client.post(
        "/api/v1/cases",
        json={
            "title": "Location Clear Test Case",
            "category": "electronics",
            "product_or_service": "Headphones",
            "location": {"state": "Maharashtra", "city": "Pune"},
            "issue_summary": "Left earcup stopped working after two weeks of use.",
            "requested_outcome": "refund",
        },
        headers=headers,
    )
    assert created.status_code == 201
    case_id = created.json()["id"]
    assert created.json()["location"] == {"state": "Maharashtra", "city": "Pune"}

    cleared = await client.patch(
        f"/api/v1/cases/{case_id}",
        json={"location": None},
        headers=headers,
    )
    assert cleared.status_code == 200
    assert cleared.json()["location"] is None

    # Verify in-process fallback when arq pool override is absent and redis_url is memory://
    settings = get_settings()
    orig_redis_url = settings.redis_url
    settings.redis_url = "memory://"
    set_arq_pool(None)
    try:
        job = await enqueue_job(
            db_session,
            job_type="case_deletion",
            task_name="run_case_deletion",
            target_id=uuid.UUID(case_id),
            idempotency_key=f"test_fallback:{case_id}",
            case_id=uuid.UUID(case_id),
            task_args=(case_id,),
        )
        assert isinstance(job, ProcessingJob)
        assert job.status == "queued"
    finally:
        settings.redis_url = orig_redis_url
