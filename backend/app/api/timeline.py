"""Case timeline and event API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.event import (
    CaseEventCreateRequest,
    CaseEventResponse,
    CaseEventUpdateRequest,
)
from app.security.ownership import verify_case_ownership
from app.services.timeline_service import (
    create_user_event,
    get_case_timeline,
    update_case_event,
)

router = APIRouter(prefix="/cases/{case_id}", tags=["timeline"])


@router.get("/timeline", response_model=list[CaseEventResponse])
async def get_timeline(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CaseEventResponse]:
    case = await verify_case_ownership(case_id, current_user, db)
    return await get_case_timeline(db, case_id=case.id)


@router.post("/events", response_model=CaseEventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    case_id: uuid.UUID,
    payload: CaseEventCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseEventResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await create_user_event(db, case=case, user=current_user, payload=payload)


@router.patch("/events/{event_id}", response_model=CaseEventResponse)
async def patch_event(
    case_id: uuid.UUID,
    event_id: uuid.UUID,
    payload: CaseEventUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseEventResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await update_case_event(
        db,
        case=case,
        user=current_user,
        event_id=event_id,
        payload=payload,
    )
