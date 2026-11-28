"""Deep tests for immutable fact review revisions, timeline sorting, and conflict detection."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fact import ExtractedFact, FactRevision
from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_fact_review_immutability_revisions_and_timeline_ordering(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    case_id = (
        await client.post(
            "/api/v1/cases",
            headers=headers,
            json={
                "title": "Fact and timeline review case",
                "category": "appliance",
                "product_or_service": "Refrigerator",
                "issue_summary": "Compressor failed repeatedly and repair dates conflict.",
                "requested_outcome": "refund",
            },
        )
    ).json()["id"]

    fact = ExtractedFact(
        case_id=uuid.UUID(case_id),
        field_key="purchase_date",
        raw_value="14-03-2026",
        normalised_value="2026-03-14",
        source_location={"page": 1},
        extraction_method="ocr",
        extraction_confidence=0.78,
        review_status="unreviewed",
    )
    fact_to_reject = ExtractedFact(
        case_id=uuid.UUID(case_id),
        field_key="serial_number",
        raw_value="GARBAGE-OCR",
        normalised_value=None,
        source_location={"page": 1},
        extraction_method="ocr",
        extraction_confidence=0.35,
        review_status="unreviewed",
    )
    db_session.add_all([fact, fact_to_reject])
    await db_session.commit()
    await db_session.refresh(fact)
    await db_session.refresh(fact_to_reject)

    # Correcting without a value returns 422
    missing_val = await client.patch(
        f"/api/v1/cases/{case_id}/facts/{fact.id}",
        headers=headers,
        json={"review_status": "corrected"},
    )
    assert missing_val.status_code == 422
    assert missing_val.json()["error"]["code"] == "CORRECTION_VALUE_REQUIRED"

    # First correction
    patch1 = await client.patch(
        f"/api/v1/cases/{case_id}/facts/{fact.id}",
        headers=headers,
        json={
            "review_status": "corrected",
            "value": "2026-03-15",
            "correction_note": "Invoice shows 15 March.",
        },
    )
    assert patch1.status_code == 200
    assert patch1.json()["raw_value"] == "14-03-2026"
    assert patch1.json()["normalised_value"] == "2026-03-15"

    # Second review (confirm) appends another immutable FactRevision
    patch2 = await client.patch(
        f"/api/v1/cases/{case_id}/facts/{fact.id}",
        headers=headers,
        json={"review_status": "confirmed", "correction_note": "Confirmed against bank receipt."},
    )
    assert patch2.status_code == 200
    assert patch2.json()["raw_value"] == "14-03-2026"
    assert patch2.json()["normalised_value"] == "2026-03-15"
    assert patch2.json()["review_status"] == "confirmed"

    # Reject garbage OCR fact
    rej = await client.patch(
        f"/api/v1/cases/{case_id}/facts/{fact_to_reject.id}",
        headers=headers,
        json={"review_status": "rejected", "correction_note": "Unreadable watermark"},
    )
    assert rej.status_code == 200
    assert rej.json()["review_status"] == "rejected"

    revisions = (
        await db_session.execute(
            select(FactRevision)
            .where(FactRevision.fact_id == fact.id)
            .order_by(FactRevision.created_at.asc())
        )
    ).scalars().all()
    assert len(revisions) == 2
    assert revisions[0].previous_value == "2026-03-14"
    assert revisions[0].new_value == "2026-03-15"
    assert revisions[1].previous_status == "corrected"
    assert revisions[1].new_status == "confirmed"

    # Timeline: conflicting purchase events + undated event + non-conflicting complaint
    await client.post(
        f"/api/v1/cases/{case_id}/events",
        headers=headers,
        json={
            "event_type": "purchase",
            "event_at": "2026-03-14",
            "actor": "seller",
            "description": "Seller system shows purchase on 14 March.",
        },
    )
    await client.post(
        f"/api/v1/cases/{case_id}/events",
        headers=headers,
        json={
            "event_type": "purchase",
            "event_at": "2026-03-15",
            "actor": "consumer",
            "description": "Printed receipt shows purchase on 15 March.",
        },
    )
    complaint_evt = (
        await client.post(
            f"/api/v1/cases/{case_id}/events",
            headers=headers,
            json={
                "event_type": "complaint",
                "event_at": "2026-04-01",
                "actor": "consumer",
                "description": "Called customer support.",
            },
        )
    ).json()
    undated_evt = (
        await client.post(
            f"/api/v1/cases/{case_id}/events",
            headers=headers,
            json={
                "event_type": "other",
                "event_at": "",
                "actor": "service_centre",
                "description": "Technician visited on unknown date.",
            },
        )
    ).json()
    assert undated_evt["event_date_precision"] == "unknown"

    # Update complaint event
    patched_evt = await client.patch(
        f"/api/v1/cases/{case_id}/events/{complaint_evt['id']}",
        headers=headers,
        json={"description": "Called customer support and logged ticket #T-10."},
    )
    assert patched_evt.status_code == 200
    assert "#T-10" in patched_evt.json()["description"]

    timeline = (
        await client.get(f"/api/v1/cases/{case_id}/timeline", headers=headers)
    ).json()
    assert len(timeline) == 4
    # Undated event sorted last; dated events sorted ascending
    assert timeline[0]["event_at"] < timeline[1]["event_at"] < timeline[2]["event_at"]
    assert timeline[3]["event_at"] is None
    # Only conflicting 'purchase' events are flagged
    assert timeline[0]["has_conflict"] is True
    assert timeline[1]["has_conflict"] is True
    assert timeline[2]["has_conflict"] is False
    assert timeline[3]["has_conflict"] is False
