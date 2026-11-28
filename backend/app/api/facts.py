"""Extracted facts review API endpoints."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.fact import ExtractedFactResponse, FactReviewRequest
from app.security.ownership import verify_case_ownership
from app.services.fact_service import list_case_facts, review_case_fact

router = APIRouter(prefix="/cases/{case_id}/facts", tags=["facts"])


@router.get("", response_model=list[ExtractedFactResponse])
async def get_facts(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ExtractedFactResponse]:
    case = await verify_case_ownership(case_id, current_user, db)
    return await list_case_facts(db, case_id=case.id)


@router.patch("/{fact_id}", response_model=ExtractedFactResponse)
async def patch_fact(
    case_id: uuid.UUID,
    fact_id: uuid.UUID,
    payload: FactReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExtractedFactResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await review_case_fact(
        db,
        case=case,
        user=current_user,
        fact_id=fact_id,
        payload=payload,
    )
