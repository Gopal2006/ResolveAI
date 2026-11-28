"""Fact management and immutable review revision service."""

import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.error_handler import AppError
from app.models.base import utc_now
from app.models.case import Case
from app.models.fact import ExtractedFact, FactRevision
from app.models.user import User
from app.schemas.fact import ExtractedFactResponse, FactReviewRequest
from app.services.audit_service import record_audit_event


def serialize_fact(fact: ExtractedFact) -> ExtractedFactResponse:
    return ExtractedFactResponse(
        id=fact.id,
        case_id=fact.case_id,
        document_version_id=fact.document_version_id,
        field_key=fact.field_key,
        raw_value=fact.raw_value,
        normalised_value=fact.normalised_value,
        source_location=fact.source_location,
        extraction_method=fact.extraction_method,
        extraction_confidence=fact.extraction_confidence,
        review_status=fact.review_status,
        reviewed_at=fact.reviewed_at,
        correction_note=fact.correction_note,
        created_at=fact.created_at,
    )


async def list_case_facts(
    db: AsyncSession, *, case_id: uuid.UUID
) -> list[ExtractedFactResponse]:
    stmt = (
        select(ExtractedFact)
        .where(ExtractedFact.case_id == case_id)
        .order_by(ExtractedFact.created_at.asc())
    )
    facts = (await db.execute(stmt)).scalars().all()
    return [serialize_fact(f) for f in facts]


async def review_case_fact(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    fact_id: uuid.UUID,
    payload: FactReviewRequest,
) -> ExtractedFactResponse:
    """Confirm, correct, or reject a fact while preserving raw_value immutably."""
    stmt = select(ExtractedFact).where(
        ExtractedFact.id == fact_id,
        ExtractedFact.case_id == case.id,
    )
    fact = (await db.execute(stmt)).scalar_one_or_none()
    if fact is None:
        raise AppError(
            code="FACT_NOT_FOUND",
            message="The requested extracted fact could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if payload.review_status == "corrected" and payload.value is None:
        raise AppError(
            code="CORRECTION_VALUE_REQUIRED",
            message="A corrected value must be provided when marking a fact as corrected.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    previous_val = fact.normalised_value
    previous_status = fact.review_status

    if payload.review_status == "corrected":
        fact.normalised_value = payload.value
    elif payload.review_status == "confirmed" and fact.normalised_value is None:
        fact.normalised_value = fact.raw_value

    fact.review_status = payload.review_status
    fact.reviewed_by_user_id = user.id
    fact.reviewed_at = utc_now()
    if payload.correction_note is not None:
        fact.correction_note = payload.correction_note

    # Preserve full immutable revision trail; never overwrite raw_value
    db.add(
        FactRevision(
            fact_id=fact.id,
            previous_value=previous_val,
            new_value=fact.normalised_value,
            previous_status=previous_status,
            new_status=payload.review_status,
            correction_note=payload.correction_note,
            changed_by_user_id=user.id,
        )
    )
    await record_audit_event(
        db,
        action="fact.reviewed",
        target_type="extracted_fact",
        target_id=fact.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"review_status": payload.review_status},
    )
    await db.commit()
    await db.refresh(fact)
    return serialize_fact(fact)
