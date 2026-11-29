"""Analysis and citation resolution API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.redis_client import get_redis
from app.schemas.analysis import (
    AnalysisRunResponse,
    AnalysisStartRequest,
    AnalysisStartResponse,
    CitationResolutionResponse,
)
from app.security.ownership import verify_case_ownership
from app.security.rate_limit import enforce_rate_limit
from app.services.analysis_service import (
    get_analysis_run,
    list_case_analyses,
    resolve_analysis_citation,
    start_case_analysis,
)

router = APIRouter(prefix="/cases/{case_id}/analyses", tags=["analyses"])


@router.get("", response_model=list[AnalysisRunResponse])
async def list_analyses(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AnalysisRunResponse]:
    case = await verify_case_ownership(case_id, current_user, db)
    return await list_case_analyses(db, case_id=case.id)


@router.post("", response_model=AnalysisStartResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_analysis(
    case_id: uuid.UUID,
    payload: AnalysisStartRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> AnalysisStartResponse:
    await enforce_rate_limit(
        redis,
        bucket="case_analysis",
        identifier=str(current_user.id),
        max_requests=settings.rate_limit_ai_requests,
        window_seconds=settings.rate_limit_ai_window_seconds,
    )
    case = await verify_case_ownership(case_id, current_user, db)
    return await start_case_analysis(db, case=case, user=current_user, payload=payload)


@router.get("/{analysis_id}", response_model=AnalysisRunResponse)
async def fetch_analysis(
    case_id: uuid.UUID,
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisRunResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await get_analysis_run(db, case_id=case.id, analysis_id=analysis_id)


@router.get(
    "/{analysis_id}/citations/{citation_id}",
    response_model=CitationResolutionResponse,
)
async def fetch_citation(
    case_id: uuid.UUID,
    analysis_id: uuid.UUID,
    citation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CitationResolutionResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await resolve_analysis_citation(
        db,
        case_id=case.id,
        analysis_id=analysis_id,
        citation_id=citation_id,
    )
