"""Focused tests for legal chunking, ingestion versioning, effective-date filtering, and hybrid RRF retrieval."""

import uuid
from datetime import date

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.rag.reranker import rerank_evidence_results, rerank_legal_results
from app.ai.rag.retriever import (
    EvidenceRetrievalResult,
    LegalRetrievalResult,
    retrieve_legal_chunks,
)
from app.knowledge.chunker import chunk_legal_document
from app.knowledge.ingestion import LegalSourceInput, ingest_legal_source
from app.knowledge.registry import is_version_effective_on
from app.knowledge.seed_india_law import seed_india_legal_sources
from app.models.legal_source import LegalSourceChunk, LegalSourceVersion
from tests.conftest import register_and_login


def test_legal_section_aware_chunking_and_oversized_split() -> None:
    raw = (
        "Section 2(7) - Consumer\n"
        "A consumer means any person who buys goods for consideration.\n\n"
        "Section 34 - District Commission\n"
        + ("Jurisdiction wording. " * 200)
    )
    chunks = chunk_legal_document(raw, document_identifier="IN-TEST-ACT", max_tokens=200, overlap_chars=80)
    assert len(chunks) >= 3
    assert chunks[0].section_number == "Section 2(7)"
    assert chunks[0].heading == "Consumer"
    assert chunks[0].locator["document_identifier"] == "IN-TEST-ACT"
    sec34_parts = [c for c in chunks if c.section_number == "Section 34"]
    assert len(sec34_parts) >= 2
    assert sec34_parts[0].locator["part"] == 1
    assert sec34_parts[1].locator["part"] == 2


@pytest.mark.asyncio
async def test_legal_ingestion_idempotency_supersession_and_effective_dates(
    db_session: AsyncSession,
) -> None:
    v1_input = LegalSourceInput(
        document_identifier="IN-TEST-RULES",
        canonical_title="Test Consumer Rules",
        source_type="rule",
        issuing_authority="Department of Consumer Affairs",
        jurisdiction="India",
        canonical_url="https://consumeraffairs.gov.in/test-rules",
        version_label="v1.0",
        published_at=date(2020, 7, 1),
        effective_from=date(2020, 7, 20),
        effective_to=None,
        status="current",
        reviewed_by="reviewer_1",
        review_notes="Initial",
        raw_text="Rule 3 - Pecuniary Limit\nLimit is twenty lakh rupees.",
    )
    v1 = await ingest_legal_source(db_session, v1_input)
    # Re-ingesting identical text is idempotent
    v1_again = await ingest_legal_source(db_session, v1_input)
    assert v1.id == v1_again.id

    # Ingesting new 'current' version supersedes v1
    v2_input = LegalSourceInput(
        document_identifier="IN-TEST-RULES",
        canonical_title="Test Consumer Rules",
        source_type="rule",
        issuing_authority="Department of Consumer Affairs",
        jurisdiction="India",
        canonical_url="https://consumeraffairs.gov.in/test-rules",
        version_label="v2.0",
        published_at=date(2021, 12, 30),
        effective_from=date(2021, 12, 30),
        effective_to=None,
        status="current",
        reviewed_by="reviewer_1",
        review_notes="Updated limit",
        raw_text="Rule 3 - Pecuniary Limit\nLimit is fifty lakh rupees.",
    )
    v2 = await ingest_legal_source(db_session, v2_input)
    await db_session.refresh(v1)
    assert v1.status == "superseded"
    assert v1.effective_to == date(2021, 12, 30)
    assert v2.supersedes_version_id == v1.id

    chunk_count = (
        await db_session.execute(
            select(func.count()).select_from(LegalSourceChunk).where(LegalSourceChunk.source_version_id == v2.id)
        )
    ).scalar_one()
    assert chunk_count == 1

    # Effective-date helper checks
    upcoming = LegalSourceVersion(
        legal_source_id=v2.legal_source_id,
        version_label="upcoming",
        effective_from=date(2027, 1, 1),
        status="upcoming",
        content_sha256="a" * 64,
    )
    withdrawn = LegalSourceVersion(
        legal_source_id=v2.legal_source_id,
        version_label="withdrawn",
        effective_from=date(2020, 1, 1),
        status="withdrawn",
        content_sha256="b" * 64,
    )
    assert is_version_effective_on(v2, date(2026, 11, 28)) is True
    assert is_version_effective_on(v2, date(2021, 1, 1)) is False
    assert is_version_effective_on(upcoming, date(2026, 11, 28)) is False
    assert is_version_effective_on(upcoming, date(2027, 2, 1)) is False
    assert is_version_effective_on(withdrawn, date(2026, 11, 28)) is False


@pytest.mark.asyncio
async def test_hybrid_retrieval_filters_reranker_and_legal_sources_api(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_india_legal_sources(db_session)

    # Filter by source_types and section_filter
    filtered = await retrieve_legal_chunks(
        db_session,
        query="fifty lakh rupees District Commission jurisdiction",
        effective_on=date(2026, 11, 28),
        source_types=["rule"],
        section_filter="Rule 3",
        top_k=5,
    )
    assert len(filtered) >= 1
    assert all(r.source_type == "rule" for r in filtered)
    assert any("Rule 3" in (r.section_number or "") for r in filtered)

    # Reranker enforces diversity per source and per document
    src_a = uuid.uuid4()
    src_b = uuid.uuid4()
    fake_legal = [
        LegalRetrievalResult(
            chunk_id=uuid.uuid4(),
            source_id=src_a,
            source_version_id=uuid.uuid4(),
            canonical_title="Act A",
            source_type="act",
            issuing_authority="India",
            canonical_url="https://example.com/a",
            document_identifier="A",
            version_label="1",
            effective_from=date(2020, 1, 1),
            effective_to=None,
            version_status="current",
            section_number=f"S{i}",
            heading=None,
            locator={},
            text="t",
            semantic_score=0.9,
            keyword_score=0.9,
            rrf_score=1.0 - i * 0.01,
        )
        for i in range(5)
    ] + [
        LegalRetrievalResult(
            chunk_id=uuid.uuid4(),
            source_id=src_b,
            source_version_id=uuid.uuid4(),
            canonical_title="Rule B",
            source_type="rule",
            issuing_authority="India",
            canonical_url="https://example.com/b",
            document_identifier="B",
            version_label="1",
            effective_from=date(2020, 1, 1),
            effective_to=None,
            version_status="current",
            section_number="R1",
            heading=None,
            locator={},
            text="t",
            semantic_score=0.5,
            keyword_score=0.5,
            rrf_score=0.1,
        )
    ]
    reranked_l = rerank_legal_results(fake_legal, max_total=4, max_per_source=2)
    assert len(reranked_l) == 3
    assert sum(1 for r in reranked_l if r.source_id == src_a) == 2
    assert sum(1 for r in reranked_l if r.source_id == src_b) == 1

    doc_a = uuid.uuid4()
    doc_b = uuid.uuid4()
    fake_ev = [
        EvidenceRetrievalResult(
            chunk_id=uuid.uuid4(),
            case_id=uuid.uuid4(),
            document_id=doc_a,
            document_version_id=uuid.uuid4(),
            original_filename="a.pdf",
            page_number=1,
            locator={},
            text="x",
            semantic_score=0.9,
            keyword_score=0.9,
            rrf_score=1.0 - i * 0.01,
        )
        for i in range(5)
    ] + [
        EvidenceRetrievalResult(
            chunk_id=uuid.uuid4(),
            case_id=uuid.uuid4(),
            document_id=doc_b,
            document_version_id=uuid.uuid4(),
            original_filename="b.pdf",
            page_number=1,
            locator={},
            text="y",
            semantic_score=0.5,
            keyword_score=0.5,
            rrf_score=0.1,
        )
    ]
    reranked_e = rerank_evidence_results(fake_ev, max_total=4, max_per_document=2)
    assert len(reranked_e) == 3

    # Legal sources API endpoints
    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    list_resp = await client.get("/api/v1/legal-sources", headers=headers)
    assert list_resp.status_code == 200
    sources = list_resp.json()
    assert len(sources) >= 6
    src_id = sources[0]["id"]

    detail_resp = await client.get(f"/api/v1/legal-sources/{src_id}", headers=headers)
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == src_id

    missing_resp = await client.get(f"/api/v1/legal-sources/{uuid.uuid4()}", headers=headers)
    assert missing_resp.status_code == 404
    assert missing_resp.json()["error"]["code"] == "LEGAL_SOURCE_NOT_FOUND"
