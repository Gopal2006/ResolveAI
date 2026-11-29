"""Tests verifying strict API contract compatibility between Next.js frontend and FastAPI backend.

Every test mirrors the exact payload, headers, cookies, and endpoint shapes called
by `frontend/src/lib/api.ts` and the frontend page components.
"""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.analysis import AnalysisRun
from tests.conftest import FakeLLMProvider, set_llm_provider


@pytest.mark.asyncio
async def test_frontend_auth_contract_and_cookies(client: AsyncClient) -> None:
    """Test auth.register, auth.login, auth.me, auth.logout using HttpOnly cookies."""
    settings = get_settings()

    # 1. Register (matches frontend auth.register)
    reg_payload = {
        "email": "priya.sharma@example.com",
        "password": "Password123",
        "display_name": "Priya Sharma",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert "user" in reg_data
    assert reg_data["user"]["email"] == "priya.sharma@example.com"
    assert reg_data["user"]["display_name"] == "Priya Sharma"
    assert "access_token" in reg_data
    # Verify cookie was set
    assert settings.auth_cookie_name in reg_res.cookies

    # 2. auth.me using cookie (frontend credentials: 'include', no Authorization header)
    cookie_header = {
        "Cookie": f"{settings.auth_cookie_name}={reg_res.cookies[settings.auth_cookie_name]}"
    }
    me_res = await client.get("/api/v1/auth/me", headers=cookie_header)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["email"] == "priya.sharma@example.com"
    assert me_data["display_name"] == "Priya Sharma"
    assert me_data["status"] == "active"

    # 3. Login (matches frontend auth.login)
    login_payload = {
        "email": "priya.sharma@example.com",
        "password": "Password123",
    }
    login_res = await client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200
    login_data = login_res.json()
    assert login_data["user"]["id"] == me_data["id"]
    new_cookie_header = {
        "Cookie": f"{settings.auth_cookie_name}={login_res.cookies[settings.auth_cookie_name]}"
    }

    # 4. Logout (matches frontend auth.logout)
    logout_res = await client.post("/api/v1/auth/logout", headers=new_cookie_header)
    assert logout_res.status_code == 204

    # 5. Subsequent me call fails with 401 and error envelope
    expired_me = await client.get("/api/v1/auth/me", headers=new_cookie_header)
    assert expired_me.status_code == 401
    err = expired_me.json()
    assert "error" in err
    assert "code" in err["error"]
    assert "request_id" in err["error"]


@pytest.mark.asyncio
async def test_frontend_case_lifecycle_contract(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test case creation, get, list, update, and delete matching frontend forms."""
    settings = get_settings()

    # Create user & auth cookie
    reg_payload = {
        "email": "case.owner@example.com",
        "password": "Password123",
        "display_name": "Case Owner",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    cookie_header = {
        "Cookie": f"{settings.auth_cookie_name}={reg_res.cookies[settings.auth_cookie_name]}"
    }

    # 1. Create case with location object (as sent by frontend/src/app/(app)/cases/new/page.tsx)
    case_payload = {
        "title": "Dell XPS 15 Backlight Display Issue",
        "category": "electronics",
        "product_or_service": "Dell XPS 15 (9530) Laptop",
        "model_or_identifier": "XPS 9530",
        "seller_name": "Reliance Digital",
        "manufacturer_name": "Dell India",
        "purchase_date": "2026-03-14",
        "location": {
            "state": "Rajasthan",
            "city": "Jaipur",
        },
        "issue_summary": "Display backlight failed within warranty period. Authorised service centre rejected claim without valid reason.",
        "requested_outcome": "repair_or_replacement",
    }

    create_res = await client.post("/api/v1/cases", json=case_payload, headers=cookie_header)
    assert create_res.status_code == 201
    case_data = create_res.json()
    case_id = case_data["id"]

    # Verify frontend Case schema expectations
    assert case_data["title"] == case_payload["title"]
    assert case_data["category"] == "electronics"
    assert case_data["product_or_service"] == case_payload["product_or_service"]
    assert case_data["seller_name"] == "Reliance Digital"
    assert case_data["purchase_date"] == "2026-03-14"
    assert case_data["location"] == {"state": "Rajasthan", "city": "Jaipur"}
    assert case_data["requested_outcome"] == "repair_or_replacement"
    assert case_data["status"] == "draft"
    assert "created_at" in case_data
    assert "updated_at" in case_data

    # 2. Get case (frontend cases.get)
    get_res = await client.get(f"/api/v1/cases/{case_id}", headers=cookie_header)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == case_id

    # 3. List cases (frontend cases.list with and without query params)
    list_res = await client.get("/api/v1/cases", headers=cookie_header)
    assert list_res.status_code == 200
    paginated = list_res.json()
    assert "items" in paginated
    assert paginated["total"] >= 1
    assert paginated["page"] == 1
    assert paginated["per_page"] == 20
    assert any(c["id"] == case_id for c in paginated["items"])

    # Query with status param (frontend cases.list({ status: "draft" }))
    filtered_res = await client.get("/api/v1/cases?status=draft", headers=cookie_header)
    assert filtered_res.status_code == 200
    assert len(filtered_res.json()["items"]) >= 1

    # 4. Update case (frontend cases.update)
    update_payload = {
        "title": "Dell XPS 15 Backlight Display Issue - Updated",
        "category": "electronics",
        "product_or_service": "Dell XPS 15 (9530) Laptop",
        "model_or_identifier": "XPS 9530",
        "seller_name": "Reliance Digital",
        "manufacturer_name": "Dell India",
        "purchase_date": "2026-03-14",
        "location": {"state": "Rajasthan", "city": "Jaipur"},
        "issue_summary": "Display backlight failed within warranty period. Customer service unresponsive.",
        "requested_outcome": "refund",
    }
    patch_res = await client.patch(
        f"/api/v1/cases/{case_id}", json=update_payload, headers=cookie_header
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["requested_outcome"] == "refund"
    assert patch_res.json()["title"] == update_payload["title"]

    # 5. Delete case (frontend cases.delete) -> returns { job_id: string }
    del_res = await client.delete(f"/api/v1/cases/{case_id}", headers=cookie_header)
    assert del_res.status_code == 202
    assert "job_id" in del_res.json()


@pytest.mark.asyncio
async def test_frontend_document_and_facts_contract(client: AsyncClient) -> None:
    """Test document upload intent, complete, fact review, and timeline events."""
    settings = get_settings()

    # Register user
    reg_payload = {
        "email": "doc.tester@example.com",
        "password": "Password123",
        "display_name": "Doc Tester",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    cookie_header = {
        "Cookie": f"{settings.auth_cookie_name}={reg_res.cookies[settings.auth_cookie_name]}"
    }

    # Create a case
    case_res = await client.post(
        "/api/v1/cases",
        json={
            "title": "Warranty Denial Phone Case",
            "category": "electronics",
            "product_or_service": "Smartphone X",
            "issue_summary": "Battery swollen within 6 months. Claim denied.",
            "requested_outcome": "repair_or_replacement",
        },
        headers=cookie_header,
    )
    case_id = case_res.json()["id"]

    # 1. documents.createUploadIntent
    intent_payload = {
        "filename": "invoice.pdf",
        "content_type": "application/pdf",
        "size_bytes": 10240,
    }
    intent_res = await client.post(
        f"/api/v1/cases/{case_id}/documents/upload-intents",
        json=intent_payload,
        headers=cookie_header,
    )
    assert intent_res.status_code == 200
    intent_data = intent_res.json()
    assert "document_id" in intent_data
    assert "upload_url" in intent_data
    assert intent_data["upload_method"] in ["PUT", "POST"]
    assert "required_headers" in intent_data
    assert "expires_at" in intent_data
    doc_id = intent_data["document_id"]

    # 2. Upload file to local storage dev endpoint (matching frontend docsApi.uploadToSignedUrl)
    upload_res = await client.put(
        intent_data["upload_url"],
        content=b"%PDF-1.4 simulated pdf invoice content",
        headers={"Content-Type": "application/pdf", **intent_data["required_headers"]},
    )
    assert upload_res.status_code in [200, 201]

    # 3. documents.completeUpload
    complete_res = await client.post(
        f"/api/v1/cases/{case_id}/documents/{doc_id}/complete", headers=cookie_header
    )
    assert complete_res.status_code == 200
    doc_data = complete_res.json()
    assert doc_data["id"] == doc_id
    assert doc_data["status"] == "accepted"
    assert doc_data["original_filename"] == "invoice.pdf"

    # 4. documents.list
    docs_list_res = await client.get(
        f"/api/v1/cases/{case_id}/documents", headers=cookie_header
    )
    assert docs_list_res.status_code == 200
    assert len(docs_list_res.json()) >= 1

    # 5. timeline.createEvent (matching frontend AddEventForm)
    event_payload = {
        "event_type": "complaint",
        "actor": "consumer",
        "description": "Called customer service desk and requested ticket #TK-991.",
        "event_at": "2026-11-01T00:00:00Z",
        "event_date_precision": "date_only",
    }
    event_res = await client.post(
        f"/api/v1/cases/{case_id}/events", json=event_payload, headers=cookie_header
    )
    assert event_res.status_code == 201
    event_data = event_res.json()
    assert event_data["event_type"] == "complaint"
    assert event_data["actor"] == "consumer"
    assert "id" in event_data

    # 6. timeline.get (matching frontend TimelinePage)
    timeline_res = await client.get(
        f"/api/v1/cases/{case_id}/timeline", headers=cookie_header
    )
    assert timeline_res.status_code == 200
    assert len(timeline_res.json()) >= 1


@pytest.mark.asyncio
async def test_frontend_analysis_and_draft_contract(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test analysis start, get, and draft create/update contracts."""
    settings = get_settings()

    # Register user
    reg_payload = {
        "email": "analysis.tester@example.com",
        "password": "Password123",
        "display_name": "Analysis Tester",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    cookie_header = {
        "Cookie": f"{settings.auth_cookie_name}={reg_res.cookies[settings.auth_cookie_name]}"
    }

    # Create a case
    case_res = await client.post(
        "/api/v1/cases",
        json={
            "title": "AC Cooling Defect Dispute",
            "category": "appliances",
            "product_or_service": "Inverter AC 1.5 Ton",
            "issue_summary": "Gas leakage within 2 months of installation. Technician refused repair under warranty.",
            "requested_outcome": "repair_or_replacement",
        },
        headers=cookie_header,
    )
    case_id = case_res.json()["id"]

    # 1. analysis.start (matching frontend AnalysisPage startMutation)
    analysis_payload = {
        "analysis_type": "case_assessment",
        "language": "en",
    }
    start_res = await client.post(
        f"/api/v1/cases/{case_id}/analyses", json=analysis_payload, headers=cookie_header
    )
    assert start_res.status_code == 202
    start_data = start_res.json()
    assert "analysis_id" in start_data
    assert start_data["status"] == "queued"
    assert "status_url" in start_data
    analysis_id = start_data["analysis_id"]

    # 2. analysis.get (matching frontend AnalysisPage polling)
    poll_res = await client.get(
        f"/api/v1/cases/{case_id}/analyses/{analysis_id}", headers=cookie_header
    )
    assert poll_res.status_code == 200
    poll_data = poll_res.json()
    assert poll_data["id"] == analysis_id
    assert poll_data["status"] in ["queued", "running", "succeeded"]

    # Mark analysis as succeeded (as worker does) so that draft generation can proceed
    analysis_obj = await db_session.get(AnalysisRun, uuid.UUID(analysis_id))
    assert analysis_obj is not None
    analysis_obj.status = "succeeded"
    await db_session.commit()

    # 3. drafts.create (matching frontend DraftsPage createMutation)
    fake_llm = FakeLLMProvider()
    set_llm_provider(fake_llm)
    draft_payload = {
        "draft_type": "company_escalation_email",
        "analysis_id": analysis_id,
        "tone": "clear_and_firm",
        "language": "en",
    }
    draft_res = await client.post(
        f"/api/v1/cases/{case_id}/drafts", json=draft_payload, headers=cookie_header
    )
    assert draft_res.status_code == 201
    draft_data = draft_res.json()
    assert draft_data["case_id"] == case_id
    assert draft_data["draft_type"] == "company_escalation_email"
    assert "body" in draft_data
    assert draft_data["version"] == 1
    draft_id = draft_data["id"]

    # 4. drafts.update (matching frontend DraftsPage saveMutation)
    update_res = await client.patch(
        f"/api/v1/cases/{case_id}/drafts/{draft_id}",
        json={"body": "Updated draft letter with additional reference numbers."},
        headers=cookie_header,
    )
    assert update_res.status_code == 200
    updated_draft = update_res.json()
    assert updated_draft["body"] == "Updated draft letter with additional reference numbers."
    assert updated_draft["version"] == 2

    # 5. exports.create (matching frontend exportsApi.create)
    export_res = await client.post(
        f"/api/v1/cases/{case_id}/exports",
        json={"type": "case_summary"},
        headers=cookie_header,
    )
    assert export_res.status_code == 202
    export_data = export_res.json()
    assert "id" in export_data
    assert export_data["status"] in ["queued", "running", "succeeded"]
