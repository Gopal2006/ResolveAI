"""Document upload intent, completion, listing, and deletion service."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.document_processing.validator import FileValidationError, inspect_file_bytes
from app.jobs.dispatcher import enqueue_job
from app.middleware.error_handler import AppError
from app.models.base import utc_now
from app.models.case import Case
from app.models.document import Document, DocumentVersion
from app.models.user import User
from app.schemas.document import (
    ALLOWED_UPLOAD_MEDIA_TYPES,
    DocumentResponse,
    UploadIntentRequest,
    UploadIntentResponse,
)
from app.security.sanitization import sanitize_filename
from app.services.audit_service import record_audit_event
from app.storage.base import StorageProvider


def serialize_document(doc: Document, latest_version: DocumentVersion | None = None) -> DocumentResponse:
    """Serialize Document ORM entity without exposing storage keys."""
    extraction_status = latest_version.extraction_status if latest_version else None
    return DocumentResponse(
        id=doc.id,
        case_id=doc.case_id,
        original_filename=doc.original_filename,
        detected_media_type=doc.detected_media_type,
        size_bytes=doc.size_bytes,
        status=doc.status,
        uploaded_at=doc.uploaded_at,
        extraction_status=extraction_status,
        is_duplicate_of_id=doc.is_duplicate_of_id,
        error_code=doc.error_code,
    )


async def create_upload_intent(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    payload: UploadIntentRequest,
    storage: StorageProvider,
    settings: Settings,
) -> UploadIntentResponse:
    """Validate upload metadata and return a short-lived signed upload URL."""
    if payload.content_type not in ALLOWED_UPLOAD_MEDIA_TYPES:
        raise AppError(
            code="UNSUPPORTED_MEDIA_TYPE",
            message=f"Unsupported file type: {payload.content_type}",
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        )

    if payload.size_bytes > settings.max_upload_size_bytes:
        raise AppError(
            code="FILE_TOO_LARGE",
            message=f"File exceeds maximum allowed size of {settings.max_upload_size_bytes // (1024 * 1024)} MB.",
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        )

    doc_count_stmt = select(func.count()).select_from(Document).where(
        Document.case_id == case.id,
        Document.deleted_at.is_(None),
    )
    current_count = int((await db.execute(doc_count_stmt)).scalar_one())
    if current_count >= settings.max_documents_per_case:
        raise AppError(
            code="DOCUMENT_LIMIT_REACHED",
            message="Maximum number of documents for this case has been reached.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    doc_id = uuid.uuid4()
    safe_name = sanitize_filename(payload.filename)
    storage_key = f"cases/{case.id}/{doc_id}/{safe_name}"

    document = Document(
        id=doc_id,
        case_id=case.id,
        uploaded_by_user_id=user.id,
        original_filename=safe_name,
        declared_media_type=payload.content_type,
        size_bytes=payload.size_bytes,
        storage_key=storage_key,
        status="quarantined",
    )
    db.add(document)
    await db.flush()

    upload_url = await storage.generate_upload_url(
        key=storage_key,
        content_type=payload.content_type,
        expires_in=settings.upload_intent_expiry_seconds,
    )
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.upload_intent_expiry_seconds)

    await record_audit_event(
        db,
        action="document.upload_intent_created",
        target_type="document",
        target_id=doc_id,
        actor_user_id=user.id,
        case_id=case.id,
    )
    await db.commit()

    return UploadIntentResponse(
        document_id=doc_id,
        upload_url=upload_url,
        upload_method="PUT",
        expires_at=expires_at,
        required_headers={"Content-Type": payload.content_type},
    )


async def _get_document_or_404(
    db: AsyncSession, case_id: uuid.UUID, document_id: uuid.UUID
) -> Document:
    stmt = select(Document).where(
        Document.id == document_id,
        Document.case_id == case_id,
        Document.deleted_at.is_(None),
    )
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if doc is None:
        raise AppError(
            code="DOCUMENT_NOT_FOUND",
            message="The requested document could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return doc


async def _get_latest_version(db: AsyncSession, document_id: uuid.UUID) -> DocumentVersion | None:
    stmt = (
        select(DocumentVersion)
        .where(DocumentVersion.document_id == document_id)
        .order_by(DocumentVersion.version_number.desc())
        .limit(1)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def complete_document_upload(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    document_id: uuid.UUID,
    storage: StorageProvider,
    settings: Settings,
) -> DocumentResponse:
    """Idempotently verify uploaded object, inspect file bytes, and enqueue extraction."""
    doc = await _get_document_or_404(db, case.id, document_id)

    # Idempotent return if already accepted/processing/ready
    if doc.status in {"accepted", "processing", "ready"}:
        latest = await _get_latest_version(db, doc.id)
        return serialize_document(doc, latest)

    meta = await storage.head_object(doc.storage_key)
    if meta is None:
        raise AppError(
            code="UPLOAD_NOT_FOUND",
            message="Uploaded file was not found in storage.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    raw_bytes = await storage.get_object(doc.storage_key)
    try:
        inspection = inspect_file_bytes(
            raw_bytes,
            declared_media_type=doc.declared_media_type,
            max_size_bytes=settings.max_upload_size_bytes,
        )
    except FileValidationError as exc:
        doc.status = "failed"
        doc.error_code = exc.code
        await record_audit_event(
            db,
            action="document.validation_failed",
            target_type="document",
            target_id=doc.id,
            outcome="failure",
            actor_user_id=user.id,
            case_id=case.id,
            metadata={"error_code": exc.code},
        )
        await db.commit()
        raise AppError(
            code=exc.code,
            message=exc.message,
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        ) from exc

    # Duplicate check within same case via SHA-256
    dup_stmt = (
        select(Document.id)
        .where(
            Document.case_id == case.id,
            Document.content_sha256 == inspection.sha256,
            Document.id != doc.id,
            Document.deleted_at.is_(None),
        )
        .limit(1)
    )
    dup_id = (await db.execute(dup_stmt)).scalar_one_or_none()

    doc.detected_media_type = inspection.detected_media_type
    doc.content_sha256 = inspection.sha256
    doc.size_bytes = inspection.size_bytes
    doc.is_duplicate_of_id = dup_id
    doc.status = "accepted"

    version = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        storage_key=doc.storage_key,
        content_sha256=inspection.sha256,
        extraction_status="pending",
    )
    db.add(version)
    await db.flush()

    await enqueue_job(
        db,
        job_type="document_extraction",
        task_name="run_document_extraction",
        target_id=version.id,
        case_id=case.id,
        idempotency_key=f"doc_extract:{version.id}",
        task_args=(str(version.id),),
    )

    await record_audit_event(
        db,
        action="document.upload_completed",
        target_type="document",
        target_id=doc.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"is_duplicate": dup_id is not None},
    )
    await db.commit()
    await db.refresh(doc)
    await db.refresh(version)
    return serialize_document(doc, version)


async def list_case_documents(
    db: AsyncSession, *, case_id: uuid.UUID
) -> list[DocumentResponse]:
    """List active documents for a case with latest extraction status."""
    stmt = (
        select(Document)
        .where(Document.case_id == case_id, Document.deleted_at.is_(None))
        .order_by(Document.uploaded_at.desc())
    )
    docs = (await db.execute(stmt)).scalars().all()
    responses: list[DocumentResponse] = []
    for doc in docs:
        latest = await _get_latest_version(db, doc.id)
        responses.append(serialize_document(doc, latest))
    return responses


async def get_case_document(
    db: AsyncSession, *, case_id: uuid.UUID, document_id: uuid.UUID
) -> DocumentResponse:
    """Fetch a single document and its extraction status."""
    doc = await _get_document_or_404(db, case_id, document_id)
    latest = await _get_latest_version(db, doc.id)
    return serialize_document(doc, latest)


async def delete_case_document(
    db: AsyncSession, *, case: Case, user: User, document_id: uuid.UUID
) -> None:
    """Immediately revoke document access and enqueue object/index cleanup."""
    doc = await _get_document_or_404(db, case.id, document_id)
    doc.deleted_at = utc_now()
    doc.status = "deletion_pending"

    await enqueue_job(
        db,
        job_type="document_deletion",
        task_name="run_document_deletion",
        target_id=doc.id,
        case_id=case.id,
        idempotency_key=f"doc_delete:{doc.id}",
        task_args=(str(doc.id),),
    )
    await record_audit_event(
        db,
        action="document.deletion_requested",
        target_type="document",
        target_id=doc.id,
        actor_user_id=user.id,
        case_id=case.id,
    )
    await db.commit()
