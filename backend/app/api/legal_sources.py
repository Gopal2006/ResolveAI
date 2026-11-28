"""Legal sources inspection API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.knowledge.registry import get_legal_source_by_id, list_legal_sources
from app.middleware.error_handler import AppError
from app.models.user import User
from app.schemas.legal import LegalSourceResponse

router = APIRouter(prefix="/legal-sources", tags=["legal-sources"])


@router.get("", response_model=list[LegalSourceResponse])
async def get_sources(
    _current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[LegalSourceResponse]:
    return await list_legal_sources(db)


@router.get("/{source_id}", response_model=LegalSourceResponse)
async def get_source(
    source_id: uuid.UUID,
    _current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LegalSourceResponse:
    src = await get_legal_source_by_id(db, source_id)
    if src is None:
        raise AppError(
            code="LEGAL_SOURCE_NOT_FOUND",
            message="The requested legal source could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return src
