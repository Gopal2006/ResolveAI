"""Draft generation and editing API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.redis_client import get_redis
from app.schemas.draft import DraftCreateRequest, DraftResponse, DraftUpdateRequest
from app.security.ownership import verify_case_ownership
from app.security.rate_limit import enforce_rate_limit
from app.services.draft_service import (
    create_case_draft,
    list_case_drafts,
    update_case_draft,
)

router = APIRouter(prefix="/cases/{case_id}/drafts", tags=["drafts"])


@router.get("", response_model=list[DraftResponse])
async def get_drafts(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DraftResponse]:
    case = await verify_case_ownership(case_id, current_user, db)
    return await list_case_drafts(db, case_id=case.id)


@router.post("", response_model=DraftResponse, status_code=status.HTTP_201_CREATED)
async def create_draft(
    case_id: uuid.UUID,
    payload: DraftCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> DraftResponse:
    await enforce_rate_limit(
        redis,
        bucket="draft_create",
        identifier=str(current_user.id),
        max_requests=settings.rate_limit_ai_requests,
        window_seconds=settings.rate_limit_ai_window_seconds,
    )
    case = await verify_case_ownership(case_id, current_user, db)
    return await create_case_draft(db, case=case, user=current_user, payload=payload)


@router.patch("/{draft_id}", response_model=DraftResponse)
async def patch_draft(
    case_id: uuid.UUID,
    draft_id: uuid.UUID,
    payload: DraftUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DraftResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await update_case_draft(
        db,
        case=case,
        user=current_user,
        draft_id=draft_id,
        payload=payload,
    )
