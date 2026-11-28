"""Groq-powered evidence-first case analysis orchestrator."""

import hashlib
import json
import logging
import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.ai.llm import get_llm_provider
from app.ai.llm.base import LLMProvider, LLMProviderError
from app.ai.rag.citation_validator import (
    CaseAnalysisLLMOutput,
    validate_analysis_citations,
)
from app.ai.rag.prompt_builder import ANALYSIS_PROMPT_VERSION, build_analysis_messages
from app.ai.rag.reranker import rerank_evidence_results, rerank_legal_results
from app.ai.rag.retriever import retrieve_evidence_chunks, retrieve_legal_chunks
from app.models.analysis import AnalysisRetrieval, AnalysisRun, Finding, LegalCitation
from app.models.base import utc_now
from app.models.case import Case
from app.models.document import Document, DocumentVersion
from app.models.event import CaseEvent
from app.models.fact import ExtractedFact
from app.models.legal_source import LegalSourceVersion

logger = logging.getLogger(__name__)

STANDARD_DISCLAIMER = (
    "This assessment is informational assistance for organising consumer complaint evidence. "
    "It is not legal advice, does not establish a legal violation, and does not guarantee an outcome."
)


def compute_fact_snapshot_hash(facts: list[ExtractedFact]) -> str:
    """Compute stable hash over facts and review statuses for run provenance."""
    canonical = [
        {
            "id": str(f.id),
            "field_key": f.field_key,
            "val": f.normalised_value if f.normalised_value is not None else f.raw_value,
            "status": f.review_status,
        }
        for f in sorted(facts, key=lambda item: str(item.id))
    ]
    encoded = json.dumps(canonical, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


async def execute_case_analysis(
    db: AsyncSession,
    *,
    analysis_run_id: uuid.UUID,
    llm: LLMProvider | None = None,
) -> AnalysisRun:
    """Run hybrid retrieval, Groq structured analysis, and deterministic citation validation."""
    run = (
        await db.execute(select(AnalysisRun).where(AnalysisRun.id == analysis_run_id))
    ).scalar_one_or_none()
    if run is None:
        raise ValueError(f"AnalysisRun {analysis_run_id} not found")

    if run.status == "succeeded":
        return run

    case = (
        await db.execute(
            select(Case).where(Case.id == run.case_id, Case.deleted_at.is_(None))
        )
    ).scalar_one_or_none()
    if case is None:
        run.status = "failed"
        run.error_code = "CASE_NOT_FOUND"
        run.completed_at = utc_now()
        await db.commit()
        return run

    run.status = "running"
    run.started_at = utc_now()
    run.prompt_version = ANALYSIS_PROMPT_VERSION
    embedder = get_embedding_provider()
    run.embedding_model = embedder.model_name
    await db.commit()

    try:
        facts = list(
            (
                await db.execute(
                    select(ExtractedFact).where(ExtractedFact.case_id == case.id)
                )
            )
            .scalars()
            .all()
        )
        events = list(
            (
                await db.execute(
                    select(CaseEvent)
                    .where(CaseEvent.case_id == case.id)
                    .order_by(CaseEvent.event_at.asc().nullslast())
                )
            )
            .scalars()
            .all()
        )
        doc_versions = list(
            (
                await db.execute(
                    select(DocumentVersion)
                    .join(Document, DocumentVersion.document_id == Document.id)
                    .where(Document.case_id == case.id, Document.deleted_at.is_(None))
                )
            )
            .scalars()
            .all()
        )

        # Build dual-domain retrieval queries
        evidence_query = (
            f"{case.product_or_service} {case.category} {case.issue_summary} "
            "warranty invoice defect repair rejection response"
        )
        legal_query = (
            f"consumer protection {case.category} {case.product_or_service} "
            f"{case.requested_outcome} defect deficiency unfair trade practice warranty limitation commission"
        )

        raw_evidence = await retrieve_evidence_chunks(
            db,
            query=evidence_query,
            case_id=case.id,
            user_id=case.owner_user_id,
            top_k=12,
            embedder=embedder,
        )
        evidence_chunks = rerank_evidence_results(raw_evidence, max_total=10)

        # Use today's date for currently effective law (never apply upcoming 2027 rules early)
        ref_date = date.today()
        raw_legal = await retrieve_legal_chunks(
            db,
            query=legal_query,
            effective_on=ref_date,
            top_k=12,
            embedder=embedder,
        )
        legal_chunks = rerank_legal_results(raw_legal, max_total=8)

        # Record retrieval provenance
        for rank, ech in enumerate(evidence_chunks, start=1):
            db.add(
                AnalysisRetrieval(
                    analysis_run_id=run.id,
                    query_category="case_evidence",
                    source_domain="evidence",
                    chunk_id=ech.chunk_id,
                    rank=rank,
                    score_metadata={
                        "semantic": ech.semantic_score,
                        "keyword": ech.keyword_score,
                        "rrf": ech.rrf_score,
                    },
                )
            )
        for rank, lch in enumerate(legal_chunks, start=1):
            db.add(
                AnalysisRetrieval(
                    analysis_run_id=run.id,
                    query_category="official_law",
                    source_domain="legal",
                    chunk_id=lch.chunk_id,
                    rank=rank,
                    score_metadata={
                        "semantic": lch.semantic_score,
                        "keyword": lch.keyword_score,
                        "rrf": lch.rrf_score,
                    },
                )
            )

        messages = build_analysis_messages(
            case=case,
            facts=facts,
            events=events,
            evidence_chunks=evidence_chunks,
            legal_chunks=legal_chunks,
            language=run.language,
        )

        provider = llm or get_llm_provider()
        llm_resp = await provider.generate(
            messages=messages,
            response_schema=CaseAnalysisLLMOutput,
            temperature=0.1,
            max_tokens=4096,
        )
        assert isinstance(llm_resp.parsed, CaseAnalysisLLMOutput)
        parsed = llm_resp.parsed

        # Load legal versions for deterministic effective-date & status validation
        version_ids = {lc.source_version_id for lc in legal_chunks}
        versions_by_id: dict[uuid.UUID, LegalSourceVersion] = {}
        if version_ids:
            ver_rows = (
                await db.execute(
                    select(LegalSourceVersion).where(LegalSourceVersion.id.in_(version_ids))
                )
            ).scalars().all()
            versions_by_id = {v.id: v for v in ver_rows}

        validated_findings, rejected_count = validate_analysis_citations(
            llm_output=parsed,
            retrieved_evidence=evidence_chunks,
            retrieved_legal=legal_chunks,
            allowed_doc_version_ids={dv.id for dv in doc_versions},
            allowed_fact_ids={f.id for f in facts},
            legal_versions_by_id=versions_by_id,
            case_id=case.id,
            reference_date=ref_date,
        )

        for vf in validated_findings:
            finding_row = Finding(
                analysis_run_id=run.id,
                category=vf.category,
                claim_type=vf.claim_type,
                statement=vf.statement,
                uncertainty=vf.uncertainty,
                counterpoints=vf.counterpoints,
                evidence_refs=vf.evidence_refs,
            )
            db.add(finding_row)
            await db.flush()

            for cit in vf.citations:
                db.add(
                    LegalCitation(
                        finding_id=finding_row.id,
                        legal_source_version_id=cit.legal_source_version_id,
                        chunk_id=cit.chunk_id,
                        quoted_span=cit.quoted_span,
                        locator=cit.locator,
                        citation_role=cit.citation_role,
                        verified=cit.verified,
                        verification_note=cit.verification_note,
                    )
                )

        limitations = list(parsed.limitations)
        if STANDARD_DISCLAIMER not in limitations:
            limitations.append(STANDARD_DISCLAIMER)

        run.model_provider = llm_resp.provider
        run.model_name_version = llm_resp.model
        run.source_snapshot = [str(vid) for vid in sorted(version_ids, key=str)]
        run.fact_snapshot_hash = compute_fact_snapshot_hash(facts)
        run.summary = parsed.summary
        run.missing_information = [q.model_dump() for q in parsed.missing_information]
        run.next_steps = [s.model_dump() for s in parsed.next_steps]
        run.limitations = limitations
        run.token_usage = {
            "prompt_tokens": llm_resp.usage.prompt_tokens,
            "completion_tokens": llm_resp.usage.completion_tokens,
            "total_tokens": llm_resp.usage.total_tokens,
            "rejected_citations": rejected_count,
        }
        run.latency_ms = llm_resp.latency_ms
        run.status = "succeeded"
        run.completed_at = utc_now()
        run.error_code = None
        await db.commit()
        await db.refresh(run)
        return run

    except LLMProviderError as exc:
        await db.rollback()
        run.status = "failed"
        run.error_code = exc.code
        run.completed_at = utc_now()
        await db.commit()
        return run
    except Exception as exc:
        await db.rollback()
        logger.exception("Case analysis failed run=%s err=%s", run.id, type(exc).__name__)
        run.status = "failed"
        run.error_code = "ANALYSIS_FAILED"
        run.completed_at = utc_now()
        await db.commit()
        return run
