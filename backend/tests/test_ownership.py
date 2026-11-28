"""Deep cross-user tenant isolation and IDOR tests across every resource and nested ID."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.analysis.case_analyzer import execute_case_analysis
from app.ai.llm import set_llm_provider
from app.ai.llm.base import LLMResponse, TokenUsage
from app.ai.rag.citation_validator import (
    CaseAnalysisLLMOutput,
    RawFindingOutput,
    RawLegalCitationInput,
)
from app.ai.rag.retriever import retrieve_evidence_chunks
from app.knowledge.seed_india_law import seed_india_legal_sources
from app.models.fact import ExtractedFact
from tests.conftest import FakeLLMProvider, register_and_login


@pytest.mark.asyncio
async def test_cross_user_isolation_across_all_endpoints_and_nested_ids(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_india_legal_sources(db_session)

    user_a, token_a = await register_and_login(client, email="alice@example.com")
    user_b, token_b = await register_and_login(client, email="bob@example.com")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Alice creates a case, document, fact, event, analysis, draft, export
    alice_case = (
        await client.post(
            "/api/v1/cases",
            headers=headers_a,
            json={
                "title": "Alice private warranty dispute",
                "category": "electronics",
                "product_or_service": "Smartphone",
                "issue_summary": "Charging port stopped working within 3 months of purchase.",
                "requested_outcome": "repair_or_replacement",
            },
        )
    ).json()
    case_id = alice_case["id"]

    # Bob creates his own case to test cross-case ID confusion
    bob_case = (
        await client.post(
            "/api/v1/cases",
            headers=headers_b,
            json={
                "title": "Bob separate case",
                "category": "electronics",
                "product_or_service": "TV",
                "issue_summary": "Television panel flickering issue after installation.",
                "requested_outcome": "refund",
            },
        )
    ).json()
    bob_case_id = bob_case["id"]

    # Create real Alice nested entities
    intent = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            headers=headers_a,
            json={"filename": "note.txt", "content_type": "text/plain", "size_bytes": 18},
        )
    ).json()
    doc_id = intent["document_id"]
    await client.put(
        intent["upload_url"].replace("http://localhost:8000", ""),
        content=b"Private invoice #1",
        headers=intent["required_headers"],
    )
    await client.post(f"/api/v1/cases/{case_id}/documents/{doc_id}/complete", headers=headers_a)

    fact = ExtractedFact(
        case_id=uuid.UUID(case_id),
        field_key="invoice_number",
        raw_value="INV-SECRET-99",
        extraction_method="plain_text",
        review_status="unreviewed",
    )
    db_session.add(fact)
    await db_session.commit()
    await db_session.refresh(fact)
    fact_id = str(fact.id)

    evt = (
        await client.post(
            f"/api/v1/cases/{case_id}/events",
            headers=headers_a,
            json={
                "event_type": "complaint",
                "event_at": "2026-10-01",
                "actor": "consumer",
                "description": "Alice reported charging failure.",
            },
        )
    ).json()
    event_id = evt["id"]

    def _analysis_resp(*, messages, response_schema):
        import re

        if response_schema is CaseAnalysisLLMOutput:
            m = re.search(r'legal_chunk_id="([0-9a-f-]+)"', messages[1]["content"])
            assert m is not None
            out = CaseAnalysisLLMOutput(
                summary="Alice private analysis.",
                findings=[
                    RawFindingOutput(
                        category="defect",
                        claim_type="legal_information",
                        statement="Defect rules apply.",
                        legal_citations=[
                            RawLegalCitationInput(legal_chunk_id=m.group(1), quoted_span="defect")
                        ],
                    )
                ],
            )
            return LLMResponse(
                content=out.model_dump_json(),
                parsed=out,
                model="llama-3.3-70b-versatile",
                provider="groq_mock",
                usage=TokenUsage(50, 25, 75),
                latency_ms=10,
            )
        return LLMResponse(
            content="Alice private draft.",
            parsed=None,
            model="llama-3.3-70b-versatile",
            provider="groq_mock",
            usage=TokenUsage(20, 10, 30),
            latency_ms=5,
        )

    set_llm_provider(FakeLLMProvider(responder=_analysis_resp))
    analysis_id = (
        await client.post(
            f"/api/v1/cases/{case_id}/analyses",
            headers=headers_a,
            json={"analysis_type": "case_assessment", "language": "en"},
        )
    ).json()["analysis_id"]
    await execute_case_analysis(db_session, analysis_run_id=uuid.UUID(analysis_id))

    analysis_body = (
        await client.get(f"/api/v1/cases/{case_id}/analyses/{analysis_id}", headers=headers_a)
    ).json()
    citation_id = analysis_body["findings"][0]["citations"][0]["id"]

    draft_id = (
        await client.post(
            f"/api/v1/cases/{case_id}/drafts",
            headers=headers_a,
            json={"draft_type": "company_escalation_email", "analysis_id": analysis_id},
        )
    ).json()["id"]

    export_id = (
        await client.post(
            f"/api/v1/cases/{case_id}/exports",
            headers=headers_a,
            json={"type": "case_summary"},
        )
    ).json()["id"]

    # Bob's case list contains ONLY Bob's case
    bob_list = await client.get("/api/v1/cases", headers=headers_b)
    assert bob_list.status_code == 200
    assert [c["id"] for c in bob_list.json()["items"]] == [bob_case_id]

    # Every Alice case-scoped & nested resource endpoint must return 404 to Bob
    bob_forbidden_checks = [
        ("GET", f"/api/v1/cases/{case_id}", None),
        ("PATCH", f"/api/v1/cases/{case_id}", {"title": "Hijacked"}),
        ("DELETE", f"/api/v1/cases/{case_id}", None),
        ("GET", f"/api/v1/cases/{case_id}/documents", None),
        ("GET", f"/api/v1/cases/{case_id}/documents/{doc_id}", None),
        ("POST", f"/api/v1/cases/{case_id}/documents/{doc_id}/complete", None),
        ("DELETE", f"/api/v1/cases/{case_id}/documents/{doc_id}", None),
        (
            "POST",
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            {"filename": "x.pdf", "content_type": "application/pdf", "size_bytes": 100},
        ),
        ("GET", f"/api/v1/cases/{case_id}/facts", None),
        (
            "PATCH",
            f"/api/v1/cases/{case_id}/facts/{fact_id}",
            {"review_status": "confirmed"},
        ),
        ("GET", f"/api/v1/cases/{case_id}/timeline", None),
        (
            "POST",
            f"/api/v1/cases/{case_id}/events",
            {"event_type": "complaint", "description": "Fake event", "actor": "consumer"},
        ),
        (
            "PATCH",
            f"/api/v1/cases/{case_id}/events/{event_id}",
            {"description": "Tampered"},
        ),
        (
            "POST",
            f"/api/v1/cases/{case_id}/analyses",
            {"analysis_type": "case_assessment", "language": "en"},
        ),
        ("GET", f"/api/v1/cases/{case_id}/analyses/{analysis_id}", None),
        (
            "GET",
            f"/api/v1/cases/{case_id}/analyses/{analysis_id}/citations/{citation_id}",
            None,
        ),
        ("GET", f"/api/v1/cases/{case_id}/drafts", None),
        (
            "POST",
            f"/api/v1/cases/{case_id}/drafts",
            {"draft_type": "company_escalation_email", "analysis_id": analysis_id},
        ),
        (
            "PATCH",
            f"/api/v1/cases/{case_id}/drafts/{draft_id}",
            {"body": "Tampered draft"},
        ),
        ("POST", f"/api/v1/cases/{case_id}/exports", {"type": "case_summary"}),
        ("GET", f"/api/v1/cases/{case_id}/exports/{export_id}", None),
    ]

    for method, url, payload in bob_forbidden_checks:
        r = await client.request(method, url, headers=headers_b, json=payload)
        assert r.status_code == 404, f"Expected 404 for Bob on {method} {url}, got {r.status_code}"
        assert r.json()["error"]["code"] == "CASE_NOT_FOUND"

    # Cross-case ID confusion under Bob's own case ID must also fail with 404
    confusion_checks = [
        ("GET", f"/api/v1/cases/{bob_case_id}/documents/{doc_id}", None),
        ("PATCH", f"/api/v1/cases/{bob_case_id}/facts/{fact_id}", {"review_status": "confirmed"}),
        ("PATCH", f"/api/v1/cases/{bob_case_id}/events/{event_id}", {"description": "Hijack"}),
        ("GET", f"/api/v1/cases/{bob_case_id}/analyses/{analysis_id}", None),
        (
            "GET",
            f"/api/v1/cases/{bob_case_id}/analyses/{analysis_id}/citations/{citation_id}",
            None,
        ),
        ("PATCH", f"/api/v1/cases/{bob_case_id}/drafts/{draft_id}", {"body": "Hijack"}),
        ("GET", f"/api/v1/cases/{bob_case_id}/exports/{export_id}", None),
    ]
    for method, url, payload in confusion_checks:
        r = await client.request(method, url, headers=headers_b, json=payload)
        assert r.status_code == 404, f"Cross-case ID confusion failed on {method} {url}"

    # Retrieval layer itself enforces ownership before returning evidence chunks
    bob_id = uuid.UUID(user_b["user"]["id"])
    chunks = await retrieve_evidence_chunks(
        db_session,
        query="charging port invoice",
        case_id=uuid.UUID(case_id),
        user_id=bob_id,
    )
    assert chunks == []
