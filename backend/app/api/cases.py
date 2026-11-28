"""Case management API endpoints."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.case import (
    CaseCreateRequest,
    CaseDeleteResponse,
    CaseResponse,
    CaseUpdateRequest,
)
from app.schemas.common import PaginatedResponse
from app.security.ownership import verify_case_ownership
from app.services.case_service import (
    create_case,
    initiate_case_deletion,
    list_cases,
    serialize_case,
    update_case,
)

router = APIRouter(prefix="/cases", tags=["cases"])


@router.get("", response_model=PaginatedResponse[CaseResponse])
async def list_user_cases(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    updated_after: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[CaseResponse]:
    items, total = await list_cases(
        db,
        user=current_user,
        page=page,
        per_page=per_page,
        status_filter=status_filter,
        updated_after=updated_after,
    )
    return PaginatedResponse[CaseResponse](
        items=items,
        total=total,
        page=page,
        per_page=per_page,
    )


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
async def create_user_case(
    payload: CaseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    return await create_case(db, user=current_user, payload=payload)


@router.get("/{case_id}", response_model=CaseResponse)
async def get_user_case(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return serialize_case(case)


@router.patch("/{case_id}", response_model=CaseResponse)
async def patch_user_case(
    case_id: uuid.UUID,
    payload: CaseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await update_case(db, user=current_user, case=case, payload=payload)


@router.delete("/{case_id}", response_model=CaseDeleteResponse, status_code=status.HTTP_202_ACCEPTED)
async def delete_user_case(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseDeleteResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    job_id = await initiate_case_deletion(db, user=current_user, case=case)
    return CaseDeleteResponse(job_id=str(job_id))
