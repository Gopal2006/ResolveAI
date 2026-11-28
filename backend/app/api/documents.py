"""Document upload and management API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import get_current_user, get_storage
from app.models.user import User
from app.redis_client import get_redis
from app.schemas.document import (
    DocumentResponse,
    UploadIntentRequest,
    UploadIntentResponse,
)
from app.security.ownership import verify_case_ownership
from app.security.rate_limit import enforce_rate_limit
from app.services.document_service import (
    complete_document_upload,
    create_upload_intent,
    delete_case_document,
    get_case_document,
    list_case_documents,
)
from app.storage.base import StorageProvider

router = APIRouter(prefix="/cases/{case_id}/documents", tags=["documents"])


@router.post("/upload-intents", response_model=UploadIntentResponse)
async def request_upload_intent(
    case_id: uuid.UUID,
    payload: UploadIntentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    storage: StorageProvider = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> UploadIntentResponse:
    await enforce_rate_limit(
        redis,
        bucket="upload_intent",
        identifier=str(current_user.id),
        max_requests=settings.rate_limit_upload_requests,
        window_seconds=settings.rate_limit_upload_window_seconds,
    )
    case = await verify_case_ownership(case_id, current_user, db)
    return await create_upload_intent(
        db,
        case=case,
        user=current_user,
        payload=payload,
        storage=storage,
        settings=settings,
    )


@router.post("/{document_id}/complete", response_model=DocumentResponse)
async def complete_upload(
    case_id: uuid.UUID,
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    storage: StorageProvider = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> DocumentResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await complete_document_upload(
        db,
        case=case,
        user=current_user,
        document_id=document_id,
        storage=storage,
        settings=settings,
    )


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    case = await verify_case_ownership(case_id, current_user, db)
    return await list_case_documents(db, case_id=case.id)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    case_id: uuid.UUID,
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    case = await verify_case_ownership(case_id, current_user, db)
    return await get_case_document(db, case_id=case.id, document_id=document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(
    case_id: uuid.UUID,
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    case = await verify_case_ownership(case_id, current_user, db)
    await delete_case_document(db, case=case, user=current_user, document_id=document_id)
