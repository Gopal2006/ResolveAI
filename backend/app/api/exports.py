"""Export generation and status API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import get_current_user, get_storage
from app.models.user import User
from app.redis_client import get_redis
from app.schemas.export import ExportCreateRequest, ExportStatusResponse
from app.security.ownership import verify_case_ownership
from app.security.rate_limit import enforce_rate_limit
from app.services.export_service import get_export_status, queue_case_export
from app.storage.base import StorageProvider

router = APIRouter(prefix="/cases/{case_id}/exports", tags=["exports"])


@router.post("", response_model=ExportStatusResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_export(
    case_id: uuid.UUID,
    payload: ExportCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> ExportStatusResponse:
    await enforce_rate_limit(
        redis,
        bucket="case_export",
        identifier=str(current_user.id),
        max_requests=settings.rate_limit_ai_requests,
        window_seconds=settings.rate_limit_ai_window_seconds,
    )
    case = await verify_case_ownership(case_id, current_user, db)
    return await queue_case_export(db, case=case, user=current_user, payload=payload)


@router.get("/{export_id}", response_model=ExportStatusResponse)
async def get_export(
    case_id: uuid.UUID,
    export_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    storage: StorageProvider = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> ExportStatusResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await get_export_status(
        db,
        case_id=case.id,
        export_id=export_id,
        storage=storage,
        settings=settings,
    )
