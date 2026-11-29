"""Case analysis service and citation resolver."""

import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.analysis.case_analyzer import compute_fact_snapshot_hash
from app.jobs.dispatcher import enqueue_job
from app.middleware.error_handler import AppError
from app.models.analysis import AnalysisRun, Finding, LegalCitation
from app.models.case import Case
from app.models.fact import ExtractedFact
from app.models.legal_source import LegalSource, LegalSourceChunk, LegalSourceVersion
from app.models.user import User
from app.schemas.analysis import (
    AnalysisRunResponse,
    AnalysisStartRequest,
    AnalysisStartResponse,
    CitationResolutionResponse,
    FindingCitationSummary,
    FindingResponse,
)
from app.services.audit_service import record_audit_event


async def start_case_analysis(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    payload: AnalysisStartRequest,
) -> AnalysisStartResponse:
    """Snapshot facts, create an AnalysisRun, and enqueue Groq analysis job."""
    facts = list(
        (
            await db.execute(
                select(ExtractedFact).where(ExtractedFact.case_id == case.id)
            )
        )
        .scalars()
        .all()
    )
    fact_hash = compute_fact_snapshot_hash(facts)

    run = AnalysisRun(
        case_id=case.id,
        requested_by_user_id=user.id,
        status="queued",
        analysis_type=payload.analysis_type,
        language=payload.language,
        fact_snapshot_hash=fact_hash,
    )
    db.add(run)
    await db.flush()

    await enqueue_job(
        db,
        job_type="case_analysis",
        task_name="run_case_analysis",
        target_id=run.id,
        case_id=case.id,
        idempotency_key=f"analysis:{run.id}",
        task_args=(str(run.id),),
    )
    await record_audit_event(
        db,
        action="analysis.queued",
        target_type="analysis_run",
        target_id=run.id,
        actor_user_id=user.id,
        case_id=case.id,
    )
    await db.commit()

    return AnalysisStartResponse(
        analysis_id=run.id,
        status="queued",
        status_url=f"/api/v1/cases/{case.id}/analyses/{run.id}",
    )


def _serialize_analysis_run(run: AnalysisRun) -> AnalysisRunResponse:
    findings_resp: list[FindingResponse] | None = None
    if run.status == "succeeded":
        findings_resp = [
            FindingResponse(
                id=f.id,
                analysis_run_id=f.analysis_run_id,
                category=f.category,
                claim_type=f.claim_type,  # type: ignore[arg-type]
                statement=f.statement,
                uncertainty=f.uncertainty,
                counterpoints=list(f.counterpoints or []),
                evidence_refs=list(f.evidence_refs or []),
                citations=[
                    FindingCitationSummary(
                        id=c.id,
                        legal_source_version_id=c.legal_source_version_id,
                        chunk_id=c.chunk_id,
                        quoted_span=c.quoted_span,
                        locator=c.locator,
                        citation_role=c.citation_role,
                        verified=c.verified,
                    )
                    for c in f.citations
                ],
                created_at=f.created_at,
            )
            for f in run.findings
        ]

    return AnalysisRunResponse(
        id=run.id,
        case_id=run.case_id,
        status=run.status,  # type: ignore[arg-type]
        model_provider=run.model_provider,
        model_name_version=run.model_name_version,
        summary=run.summary,
        missing_information=run.missing_information,
        next_steps=run.next_steps,
        limitations=run.limitations,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error_code=run.error_code,
        findings=findings_resp,
    )


async def list_case_analyses(
    db: AsyncSession, *, case_id: uuid.UUID
) -> list[AnalysisRunResponse]:
    """List analysis runs for a case, newest first."""
    stmt = (
        select(AnalysisRun)
        .options(selectinload(AnalysisRun.findings).selectinload(Finding.citations))
        .where(AnalysisRun.case_id == case_id)
        .order_by(AnalysisRun.created_at.desc())
    )
    runs = (await db.execute(stmt)).scalars().all()
    return [_serialize_analysis_run(r) for r in runs]


async def get_analysis_run(
    db: AsyncSession, *, case_id: uuid.UUID, analysis_id: uuid.UUID
) -> AnalysisRunResponse:
    stmt = (
        select(AnalysisRun)
        .options(selectinload(AnalysisRun.findings).selectinload(Finding.citations))
        .where(AnalysisRun.id == analysis_id, AnalysisRun.case_id == case_id)
    )
    run = (await db.execute(stmt)).scalar_one_or_none()
    if run is None:
        raise AppError(
            code="ANALYSIS_NOT_FOUND",
            message="The requested analysis run could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return _serialize_analysis_run(run)


async def resolve_analysis_citation(
    db: AsyncSession,
    *,
    case_id: uuid.UUID,
    analysis_id: uuid.UUID,
    citation_id: uuid.UUID,
) -> CitationResolutionResponse:
    """Resolve a citation within a case-owned analysis run to its full official passage."""
    stmt = (
        select(LegalCitation, LegalSourceChunk, LegalSourceVersion, LegalSource)
        .join(Finding, LegalCitation.finding_id == Finding.id)
        .join(AnalysisRun, Finding.analysis_run_id == AnalysisRun.id)
        .join(LegalSourceChunk, LegalCitation.chunk_id == LegalSourceChunk.id)
        .join(LegalSourceVersion, LegalCitation.legal_source_version_id == LegalSourceVersion.id)
        .join(LegalSource, LegalSourceVersion.legal_source_id == LegalSource.id)
        .where(
            LegalCitation.id == citation_id,
            AnalysisRun.id == analysis_id,
            AnalysisRun.case_id == case_id,
        )
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise AppError(
            code="CITATION_NOT_FOUND",
            message="The requested citation could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    cit, chunk, ver, src = row
    return CitationResolutionResponse(
        id=cit.id,
        finding_id=cit.finding_id,
        quoted_span=cit.quoted_span,
        locator=cit.locator,
        citation_role=cit.citation_role,
        verified=cit.verified,
        verification_note=cit.verification_note,
        source_title=src.canonical_title,
        source_type=src.source_type,
        issuing_authority=src.issuing_authority,
        canonical_url=src.canonical_url,
        version_label=ver.version_label,
        effective_from=ver.effective_from,
        effective_to=ver.effective_to,
        version_status=ver.status,
        section_number=chunk.section_number,
        passage_text=chunk.text,
    )
