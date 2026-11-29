"""Admin API endpoints strictly protected by RBAC (`role == 'admin'`)."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.database import get_db
from app.dependencies import require_roles
from app.knowledge.registry import list_legal_sources
from app.knowledge.seed_india_law import seed_india_legal_sources
from app.models.user import User
from app.schemas.admin import (
    AdminAuditEventResponse,
    AdminJobResponse,
    AdminLegalSourceIngestRequest,
    AdminLegalVersionUpdateRequest,
    AdminOverviewResponse,
    AdminUserResponse,
    AdminUserUpdateRequest,
)
from app.schemas.common import PaginatedResponse
from app.schemas.legal import LegalSourceResponse, LegalSourceVersionResponse
from app.services.admin_service import (
    get_admin_overview,
    ingest_admin_legal_source,
    list_admin_audit_events,
    list_admin_jobs,
    list_admin_users,
    retry_admin_job,
    update_admin_legal_version,
    update_admin_user,
)

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_roles("admin"))],
)


@router.get("/overview", response_model=AdminOverviewResponse)
async def admin_overview(
    db: AsyncSession = Depends(get_db),
) -> AdminOverviewResponse:
    """Aggregate platform statistics for the admin dashboard."""
    return await get_admin_overview(db)


@router.get("/users", response_model=PaginatedResponse[AdminUserResponse])
async def admin_list_users(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    role: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[AdminUserResponse]:
    """List users with filtering and pagination."""
    items, total = await list_admin_users(
        db,
        page=page,
        per_page=per_page,
        role=role,
        status_filter=status_filter,
        search=search,
    )
    return PaginatedResponse[AdminUserResponse](
        items=items, total=total, page=page, per_page=per_page
    )


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
async def admin_update_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> AdminUserResponse:
    """Update a user's RBAC role or active/disabled status."""
    return await update_admin_user(
        db,
        admin_user=admin_user,
        target_user_id=user_id,
        payload=payload,
    )


@router.get("/legal-sources", response_model=list[LegalSourceResponse])
async def admin_list_legal_sources(
    db: AsyncSession = Depends(get_db),
) -> list[LegalSourceResponse]:
    """List all curated legal sources and versions."""
    return await list_legal_sources(db)


@router.post(
    "/legal-sources",
    response_model=LegalSourceVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def admin_ingest_legal_source(
    payload: AdminLegalSourceIngestRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> LegalSourceVersionResponse:
    """Ingest a new official legal source or version into the RAG knowledge base."""
    embedder = get_embedding_provider()
    return await ingest_admin_legal_source(
        db,
        admin_user=admin_user,
        payload=payload,
        embedder=embedder,
    )


@router.post("/legal-sources/seed", status_code=status.HTTP_200_OK)
async def admin_seed_legal_sources(
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    """Seed or refresh the curated Indian consumer-law corpus."""
    embedder = get_embedding_provider()
    seeded_count = await seed_india_legal_sources(db, embedder=embedder)
    return {"seeded_versions": seeded_count}


@router.patch(
    "/legal-sources/{source_id}/versions/{version_id}",
    response_model=LegalSourceVersionResponse,
)
async def admin_update_legal_version(
    source_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: AdminLegalVersionUpdateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> LegalSourceVersionResponse:
    """Update version status (current/upcoming/superseded/withdrawn) and review notes."""
    return await update_admin_legal_version(
        db,
        admin_user=admin_user,
        source_id=source_id,
        version_id=version_id,
        payload=payload,
    )


@router.get("/jobs", response_model=PaginatedResponse[AdminJobResponse])
async def admin_list_jobs(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    job_type: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[AdminJobResponse]:
    """List background processing jobs."""
    items, total = await list_admin_jobs(
        db,
        page=page,
        per_page=per_page,
        status_filter=status_filter,
        job_type=job_type,
    )
    return PaginatedResponse[AdminJobResponse](
        items=items, total=total, page=page, per_page=per_page
    )


@router.post("/jobs/{job_id}/retry", response_model=AdminJobResponse)
async def admin_retry_job(
    job_id: uuid.UUID,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> AdminJobResponse:
    """Retry a failed background job."""
    return await retry_admin_job(db, admin_user=admin_user, job_id=job_id)


@router.get("/audit-events", response_model=PaginatedResponse[AdminAuditEventResponse])
async def admin_list_audit_events(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
    action: str | None = Query(default=None),
    actor_user_id: uuid.UUID | None = Query(default=None),
    target_type: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[AdminAuditEventResponse]:
    """List audit trail events."""
    items, total = await list_admin_audit_events(
        db,
        page=page,
        per_page=per_page,
        action=action,
        actor_user_id=actor_user_id,
        target_type=target_type,
    )
    return PaginatedResponse[AdminAuditEventResponse](
        items=items, total=total, page=page, per_page=per_page
    )
