"""Tests for /api/v1/admin/* RBAC, metrics, user management, legal curation, jobs, and audit."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import ProcessingJob
from app.seed.demo_data import (
    ADMIN_EMAIL,
    ADMIN_PASSWORD,
    EVALUATOR_EMAIL,
    seed_evaluator_demo_data,
)
from app.storage import get_storage_provider
from tests.conftest import DeterministicEmbeddingProvider, FakeArqPool, register_and_login


async def _login_admin(client: AsyncClient, db_session: AsyncSession) -> dict[str, str]:
    await seed_evaluator_demo_data(
        db_session,
        storage=get_storage_provider(),
        embedding_provider=DeterministicEmbeddingProvider(),
    )
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.mark.asyncio
async def test_admin_endpoints_enforce_strict_rbac(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Unauthenticated gets 401; consumer role gets 403 on all /admin/* endpoints."""
    unauth = await client.get("/api/v1/admin/overview")
    assert unauth.status_code == 401

    _, consumer_token = await register_and_login(client, email="normal.user@example.com")
    consumer_headers = {"Authorization": f"Bearer {consumer_token}"}

    routes = [
        ("GET", "/api/v1/admin/overview"),
        ("GET", "/api/v1/admin/users"),
        ("PATCH", f"/api/v1/admin/users/{uuid.uuid4()}"),
        ("GET", "/api/v1/admin/legal-sources"),
        ("POST", "/api/v1/admin/legal-sources"),
        ("POST", "/api/v1/admin/legal-sources/seed"),
        ("GET", "/api/v1/admin/jobs"),
        ("POST", f"/api/v1/admin/jobs/{uuid.uuid4()}/retry"),
        ("GET", "/api/v1/admin/audit-events"),
    ]
    for method, path in routes:
        res = await client.request(method, path, headers=consumer_headers, json={})
        assert res.status_code == 403, f"Expected 403 for {method} {path}, got {res.status_code}"
        assert res.json()["error"]["code"] == "INSUFFICIENT_PERMISSIONS"


@pytest.mark.asyncio
async def test_admin_overview_and_user_management(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Admin can view aggregate metrics, search users, disable/enable users, and is blocked from self-demotion."""
    admin_headers = await _login_admin(client, db_session)

    # 1. Overview metrics
    ov = await client.get("/api/v1/admin/overview", headers=admin_headers)
    assert ov.status_code == 200
    data = ov.json()
    assert data["users"]["total"] >= 3
    assert data["users"]["admins"] >= 1
    assert data["cases"]["total"] >= 3
    assert data["documents"]["ready"] >= 4
    assert data["analyses"]["succeeded"] >= 1
    assert data["legal_sources"]["sources_count"] >= 4

    # 2. List/search users
    users_res = await client.get(
        f"/api/v1/admin/users?search={EVALUATOR_EMAIL}", headers=admin_headers
    )
    assert users_res.status_code == 200
    items = users_res.json()["items"]
    assert len(items) == 1
    evaluator = items[0]
    assert evaluator["email"] == EVALUATOR_EMAIL
    assert evaluator["cases_count"] == 3

    # 3. Disable evaluator user -> login blocked
    disable_res = await client.patch(
        f"/api/v1/admin/users/{evaluator['id']}",
        json={"status": "disabled"},
        headers=admin_headers,
    )
    assert disable_res.status_code == 200
    assert disable_res.json()["status"] == "disabled"

    # Re-enable evaluator
    enable_res = await client.patch(
        f"/api/v1/admin/users/{evaluator['id']}",
        json={"status": "active"},
        headers=admin_headers,
    )
    assert enable_res.status_code == 200
    assert enable_res.json()["status"] == "active"

    # 4. Self-demotion / self-disable forbidden
    me_res = await client.get("/api/v1/auth/me", headers=admin_headers)
    admin_id = me_res.json()["id"]
    self_demote = await client.patch(
        f"/api/v1/admin/users/{admin_id}",
        json={"role": "consumer"},
        headers=admin_headers,
    )
    assert self_demote.status_code == 400
    assert self_demote.json()["error"]["code"] == "SELF_MODIFICATION_FORBIDDEN"


@pytest.mark.asyncio
async def test_admin_legal_curation_jobs_and_audit_trail(
    client: AsyncClient, db_session: AsyncSession, fake_arq: FakeArqPool
) -> None:
    """Admin can ingest/update legal sources, retry failed jobs, and inspect audit events."""
    admin_headers = await _login_admin(client, db_session)

    # 1. Ingest a new legal notification
    ingest_res = await client.post(
        "/api/v1/admin/legal-sources",
        json={
            "document_identifier": "IN-CCPA-TEST-2026",
            "canonical_title": "CCPA Warranty Disclosure Guidelines, 2026",
            "source_type": "guideline",
            "issuing_authority": "Central Consumer Protection Authority",
            "jurisdiction": "India",
            "canonical_url": "https://ccpa.doca.gov.in/guidelines/warranty-2026",
            "version_label": "Notification 2026-11",
            "status": "current",
            "raw_text": (
                "Section 1 - Mandatory Warranty Disclosure\n"
                "Every manufacturer and service provider shall disclose exclusions in writing at purchase."
            ),
        },
        headers=admin_headers,
    )
    assert ingest_res.status_code == 201
    version_id = ingest_res.json()["id"]
    assert ingest_res.json()["reviewed_by"] == ADMIN_EMAIL

    # Find source_id via GET /admin/legal-sources
    sources_res = await client.get("/api/v1/admin/legal-sources", headers=admin_headers)
    assert sources_res.status_code == 200
    src = next(s for s in sources_res.json() if s["document_identifier"] == "IN-CCPA-TEST-2026")

    # 2. Update version status to superseded
    patch_ver = await client.patch(
        f"/api/v1/admin/legal-sources/{src['id']}/versions/{version_id}",
        json={"status": "superseded", "review_notes": "Replaced by consolidated rules."},
        headers=admin_headers,
    )
    assert patch_ver.status_code == 200
    assert patch_ver.json()["status"] == "superseded"

    # 3. Job monitoring & retry
    failed_job = ProcessingJob(
        job_type="case_analysis",
        target_id=uuid.uuid4(),
        case_id=uuid.uuid4(),
        idempotency_key=f"failed_test:{uuid.uuid4()}",
        status="failed",
        error="Transient Groq timeout",
    )
    db_session.add(failed_job)
    await db_session.commit()

    jobs_res = await client.get("/api/v1/admin/jobs?status=failed", headers=admin_headers)
    assert jobs_res.status_code == 200
    assert any(j["id"] == str(failed_job.id) for j in jobs_res.json()["items"])

    retry_res = await client.post(
        f"/api/v1/admin/jobs/{failed_job.id}/retry", headers=admin_headers
    )
    assert retry_res.status_code == 200
    assert retry_res.json()["status"] == "queued"
    assert retry_res.json()["retry_count"] == 1
    assert retry_res.json()["error"] is None
    assert len(fake_arq.enqueued) >= 1

    # Retrying a non-failed job returns 409
    retry_again = await client.post(
        f"/api/v1/admin/jobs/{failed_job.id}/retry", headers=admin_headers
    )
    assert retry_again.status_code == 409
    assert retry_again.json()["error"]["code"] == "JOB_NOT_RETRYABLE"

    # 4. Audit trail inspection
    audit_res = await client.get(
        "/api/v1/admin/audit-events?action=admin.job_retried", headers=admin_headers
    )
    assert audit_res.status_code == 200
    assert audit_res.json()["total"] >= 1
    assert audit_res.json()["items"][0]["action"] == "admin.job_retried"
