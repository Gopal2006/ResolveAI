"""Complaint draft creation, listing, and editing service."""

import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.analysis.draft_generator import generate_grounded_draft_body
from app.ai.llm.base import LLMProvider, LLMProviderError
from app.middleware.error_handler import AppError
from app.models.analysis import AnalysisRun
from app.models.case import Case
from app.models.draft import Draft
from app.models.event import CaseEvent
from app.models.fact import ExtractedFact
from app.models.user import User
from app.schemas.draft import DraftCreateRequest, DraftResponse, DraftUpdateRequest
from app.services.audit_service import record_audit_event


def serialize_draft(draft: Draft) -> DraftResponse:
    return DraftResponse(
        id=draft.id,
        case_id=draft.case_id,
        analysis_run_id=draft.analysis_run_id,
        draft_type=draft.draft_type,
        tone=draft.tone,
        language=draft.language,
        body=draft.body,
        version=draft.version,
        status=draft.status,
        created_at=draft.created_at,
        updated_at=draft.updated_at,
    )


async def list_case_drafts(
    db: AsyncSession, *, case_id: uuid.UUID
) -> list[DraftResponse]:
    stmt = (
        select(Draft)
        .where(Draft.case_id == case_id)
        .order_by(Draft.created_at.desc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [serialize_draft(d) for d in rows]


async def create_case_draft(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    payload: DraftCreateRequest,
    llm: LLMProvider | None = None,
) -> DraftResponse:
    """Create a grounded editable draft from an analysis run and confirmed facts."""
    run_stmt = (
        select(AnalysisRun)
        .options(selectinload(AnalysisRun.findings))
        .where(
            AnalysisRun.id == payload.analysis_id,
            AnalysisRun.case_id == case.id,
        )
    )
    analysis = (await db.execute(run_stmt)).scalar_one_or_none()
    if analysis is None:
        raise AppError(
            code="ANALYSIS_NOT_FOUND",
            message="The referenced analysis run could not be found for this case.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if analysis.status != "succeeded":
        raise AppError(
            code="ANALYSIS_NOT_READY",
            message="Wait for the analysis run to complete before generating a draft.",
            status_code=status.HTTP_409_CONFLICT,
        )

    facts = list(
        (await db.execute(select(ExtractedFact).where(ExtractedFact.case_id == case.id)))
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

    try:
        body = await generate_grounded_draft_body(
            case=case,
            analysis=analysis,
            findings=list(analysis.findings),
            facts=facts,
            events=events,
            draft_type=payload.draft_type,
            tone=payload.tone,
            language=payload.language,
            llm=llm,
        )
    except LLMProviderError as exc:
        raise AppError(
            code=exc.code,
            message=exc.message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc

    draft = Draft(
        case_id=case.id,
        analysis_run_id=analysis.id,
        draft_type=payload.draft_type,
        tone=payload.tone,
        language=payload.language,
        body=body,
        version=1,
        status="draft",
    )
    db.add(draft)
    await db.flush()
    await record_audit_event(
        db,
        action="draft.created",
        target_type="draft",
        target_id=draft.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"draft_type": payload.draft_type},
    )
    await db.commit()
    await db.refresh(draft)
    return serialize_draft(draft)


async def update_case_draft(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    draft_id: uuid.UUID,
    payload: DraftUpdateRequest,
) -> DraftResponse:
    """Save user edits to a draft and increment its version number."""
    stmt = select(Draft).where(Draft.id == draft_id, Draft.case_id == case.id)
    draft = (await db.execute(stmt)).scalar_one_or_none()
    if draft is None:
        raise AppError(
            code="DRAFT_NOT_FOUND",
            message="The requested draft could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    draft.body = payload.body
    draft.version += 1
    draft.status = "edited"

    await record_audit_event(
        db,
        action="draft.updated",
        target_type="draft",
        target_id=draft.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"version": draft.version},
    )
    await db.commit()
    await db.refresh(draft)
    return serialize_draft(draft)
