"""Legal sources inspection API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.database import get_db
from app.dependencies import get_current_user, require_roles
from app.knowledge.registry import get_legal_source_by_id, list_legal_sources
from app.knowledge.seed_india_law import seed_india_legal_sources
from app.middleware.error_handler import AppError
from app.models.user import User
from app.schemas.legal import LegalSourceResponse

router = APIRouter(prefix="/legal-sources", tags=["legal-sources"])


@router.post("/seed", status_code=status.HTTP_200_OK)
async def seed_sources(
    _admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    """Admin-only endpoint to ingest/refresh the curated Indian consumer-law corpus."""
    embedding_provider = get_embedding_provider()
    seeded_count = await seed_india_legal_sources(db, embedder=embedding_provider)
    return {"seeded_versions": seeded_count}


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
