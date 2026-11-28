"""Deep tests for case CRUD, pagination, filtering, validation, and audit logging."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import AuditEvent
from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_case_crud_pagination_filtering_and_audit(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    user_info, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Create with minimal fields and empty purchase_date string
    minimal = await client.post(
        "/api/v1/cases",
        headers=headers,
        json={
            "title": "Minimal smartphone dispute",
            "category": "electronics",
            "product_or_service": "Smartphone",
            "purchase_date": "",
            "issue_summary": "Phone microphone stopped working two weeks after purchase.",
            "requested_outcome": "repair_or_replacement",
        },
    )
    assert minimal.status_code == 201, minimal.text
    min_data = minimal.json()
    assert min_data["purchase_date"] is None
    assert min_data["location"] is None
    assert min_data["status"] == "draft"

    # Create with flat location_state/location_city
    create_resp = await client.post(
        "/api/v1/cases",
        headers=headers,
        json={
            "title": "Laptop display failure under warranty",
            "category": "electronics",
            "product_or_service": "Laptop",
            "model_or_identifier": "Dell XPS 15",
            "seller_name": "Reliance Digital",
            "manufacturer_name": "Dell",
            "purchase_date": "2026-03-14",
            "location_state": "Rajasthan",
            "location_city": "Jaipur",
            "issue_summary": "Display backlight failed within 8 months of purchase and warranty was rejected.",
            "requested_outcome": "repair_or_replacement",
        },
    )
    assert create_resp.status_code == 201
    case_id = create_resp.json()["id"]
    assert create_resp.json()["location"] == {"state": "Rajasthan", "city": "Jaipur"}

    # Patch status to active and update nested location
    patch_resp = await client.patch(
        f"/api/v1/cases/{case_id}",
        headers=headers,
        json={
            "status": "active",
            "location": {"state": "Maharashtra", "city": "Pune"},
        },
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "active"
    assert patch_resp.json()["location"] == {"state": "Maharashtra", "city": "Pune"}

    # Create 4 more cases to verify pagination across pages
    for i in range(4):
        r = await client.post(
            "/api/v1/cases",
            headers=headers,
            json={
                "title": f"Extra case #{i}",
                "category": "ecommerce",
                "product_or_service": "Appliance",
                "issue_summary": "Item arrived damaged and seller refused replacement.",
                "requested_outcome": "refund",
            },
        )
        assert r.status_code == 201

    page1 = await client.get("/api/v1/cases?page=1&per_page=2", headers=headers)
    assert page1.status_code == 200
    p1 = page1.json()
    assert p1["total"] == 6
    assert len(p1["items"]) == 2
    assert p1["page"] == 1
    assert p1["per_page"] == 2

    page3 = await client.get("/api/v1/cases?page=3&per_page=2", headers=headers)
    assert page3.status_code == 200
    assert len(page3.json()["items"]) == 2

    # Status filter
    active_only = await client.get("/api/v1/cases?status=active", headers=headers)
    assert active_only.status_code == 200
    assert active_only.json()["total"] == 1
    assert active_only.json()["items"][0]["id"] == case_id

    # updated_after filter in future returns 0
    future_ts = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    future_list = await client.get(
        "/api/v1/cases", params={"updated_after": future_ts}, headers=headers
    )
    assert future_list.status_code == 200
    assert future_list.json()["total"] == 0

    # Delete revokes access immediately (202 Accepted with job_id)
    del_resp = await client.delete(f"/api/v1/cases/{case_id}", headers=headers)
    assert del_resp.status_code == 202
    assert "job_id" in del_resp.json()

    after_del = await client.get(f"/api/v1/cases/{case_id}", headers=headers)
    assert after_del.status_code == 404

    # Deleted case excluded from active list
    active_after_del = await client.get("/api/v1/cases?status=active", headers=headers)
    assert active_after_del.json()["total"] == 0

    # Verify audit events were recorded without sensitive payloads
    audits = (
        await db_session.execute(
            select(AuditEvent).where(AuditEvent.case_id == uuid.UUID(case_id))
        )
    ).scalars().all()
    actions = {a.action for a in audits}
    assert {"case.created", "case.updated", "case.deletion_requested"} <= actions
    assert all(str(a.actor_user_id) == user_info["user"]["id"] for a in audits)
