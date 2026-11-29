"""Admin business logic: system metrics, user management, legal curation, jobs, and audit."""

import uuid

from fastapi import status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings.base import EmbeddingProvider
from app.jobs.dispatcher import dispatch_existing_job
from app.knowledge.ingestion import LegalSourceInput, ingest_legal_source
from app.middleware.error_handler import AppError
from app.models.analysis import AnalysisRun
from app.models.case import Case
from app.models.document import Document
from app.models.job import AuditEvent, ProcessingJob
from app.models.legal_source import LegalSource, LegalSourceChunk, LegalSourceVersion
from app.models.user import User
from app.schemas.admin import (
    AdminAnalysisCounts,
    AdminAuditEventResponse,
    AdminCaseCounts,
    AdminDocumentCounts,
    AdminJobCounts,
    AdminJobResponse,
    AdminLegalSourceCounts,
    AdminLegalSourceIngestRequest,
    AdminLegalVersionUpdateRequest,
    AdminOverviewResponse,
    AdminUserCounts,
    AdminUserResponse,
    AdminUserUpdateRequest,
)
from app.schemas.legal import LegalSourceVersionResponse
from app.services.audit_service import record_audit_event

JOB_TYPE_TO_TASK: dict[str, str] = {
    "document_extraction": "run_document_extraction",
    "case_analysis": "run_case_analysis",
    "export_generation": "run_export_generation",
    "document_deletion": "run_document_deletion",
    "case_deletion": "run_case_deletion",
}


async def get_admin_overview(db: AsyncSession) -> AdminOverviewResponse:
    """Compute platform-wide aggregate metrics without exposing user PII or document text."""
    user_rows = (
        await db.execute(select(User.role, User.status, func.count()).group_by(User.role, User.status))
    ).all()
    u_total = u_active = u_disabled = u_admins = u_consumers = 0
    for role, u_status, cnt in user_rows:
        count = int(cnt)
        u_total += count
        if u_status == "active":
            u_active += count
        elif u_status == "disabled":
            u_disabled += count
        if role == "admin":
            u_admins += count
        else:
            u_consumers += count

    case_rows = (
        await db.execute(
            select(Case.status, func.count())
            .where(Case.deleted_at.is_(None))
            .group_by(Case.status)
        )
    ).all()
    case_map: dict[str, int] = {str(st): int(cnt) for st, cnt in case_rows}

    doc_rows = (
        await db.execute(
            select(Document.status, func.count())
            .where(Document.deleted_at.is_(None))
            .group_by(Document.status)
        )
    ).all()
    doc_map: dict[str, int] = {str(st): int(cnt) for st, cnt in doc_rows}

    analysis_rows = (
        await db.execute(select(AnalysisRun.status, func.count()).group_by(AnalysisRun.status))
    ).all()
    ana_map: dict[str, int] = {str(st): int(cnt) for st, cnt in analysis_rows}

    job_rows = (
        await db.execute(select(ProcessingJob.status, func.count()).group_by(ProcessingJob.status))
    ).all()
    job_map: dict[str, int] = {str(st): int(cnt) for st, cnt in job_rows}

    sources_count = int((await db.execute(select(func.count()).select_from(LegalSource))).scalar_one())
    current_ver_count = int(
        (
            await db.execute(
                select(func.count())
                .select_from(LegalSourceVersion)
                .where(LegalSourceVersion.status == "current")
            )
        ).scalar_one()
    )
    upcoming_ver_count = int(
        (
            await db.execute(
                select(func.count())
                .select_from(LegalSourceVersion)
                .where(LegalSourceVersion.status == "upcoming")
            )
        ).scalar_one()
    )
    chunks_count = int(
        (await db.execute(select(func.count()).select_from(LegalSourceChunk))).scalar_one()
    )

    return AdminOverviewResponse(
        users=AdminUserCounts(
            total=u_total,
            active=u_active,
            disabled=u_disabled,
            admins=u_admins,
            consumers=u_consumers,
        ),
        cases=AdminCaseCounts(
            total=sum(case_map.values()),
            draft=case_map.get("draft", 0),
            active=case_map.get("active", 0),
            waiting=case_map.get("waiting", 0),
            resolved=case_map.get("resolved", 0),
            closed=case_map.get("closed", 0),
            archived=case_map.get("archived", 0),
        ),
        documents=AdminDocumentCounts(
            total=sum(doc_map.values()),
            ready=doc_map.get("ready", 0),
            processing=doc_map.get("processing", 0) + doc_map.get("accepted", 0),
            failed=doc_map.get("failed", 0),
        ),
        analyses=AdminAnalysisCounts(
            total=sum(ana_map.values()),
            succeeded=ana_map.get("succeeded", 0),
            failed=ana_map.get("failed", 0),
            queued_or_running=ana_map.get("queued", 0) + ana_map.get("running", 0),
        ),
        jobs=AdminJobCounts(
            queued=job_map.get("queued", 0),
            running=job_map.get("running", 0),
            succeeded=job_map.get("succeeded", 0),
            failed=job_map.get("failed", 0),
        ),
        legal_sources=AdminLegalSourceCounts(
            sources_count=sources_count,
            current_versions_count=current_ver_count,
            upcoming_versions_count=upcoming_ver_count,
            chunks_count=chunks_count,
        ),
    )


async def list_admin_users(
    db: AsyncSession,
    *,
    page: int = 1,
    per_page: int = 20,
    role: str | None = None,
    status_filter: str | None = None,
    search: str | None = None,
) -> tuple[list[AdminUserResponse], int]:
    """List paginated users with case counts for admin management."""
    conditions = []
    if role:
        conditions.append(User.role == role)
    if status_filter:
        conditions.append(User.status == status_filter)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(or_(User.email.ilike(pattern), User.display_name.ilike(pattern)))

    total = int(
        (await db.execute(select(func.count()).select_from(User).where(*conditions))).scalar_one()
    )

    offset = (page - 1) * per_page
    users = (
        (
            await db.execute(
                select(User)
                .where(*conditions)
                .order_by(User.created_at.desc())
                .offset(offset)
                .limit(per_page)
            )
        )
        .scalars()
        .all()
    )

    user_ids = [u.id for u in users]
    case_counts: dict[uuid.UUID, int] = {}
    if user_ids:
        count_rows = (
            await db.execute(
                select(Case.owner_user_id, func.count())
                .where(Case.owner_user_id.in_(user_ids), Case.deleted_at.is_(None))
                .group_by(Case.owner_user_id)
            )
        ).all()
        case_counts = {uid: int(cnt) for uid, cnt in count_rows}

    items = [
        AdminUserResponse(
            id=u.id,
            email=u.email,
            display_name=u.display_name,
            role=u.role,  # type: ignore[arg-type]
            status=u.status,  # type: ignore[arg-type]
            cases_count=case_counts.get(u.id, 0),
            created_at=u.created_at,
            updated_at=u.updated_at,
        )
        for u in users
    ]
    return items, total


async def update_admin_user(
    db: AsyncSession,
    *,
    admin_user: User,
    target_user_id: uuid.UUID,
    payload: AdminUserUpdateRequest,
) -> AdminUserResponse:
    """Update a user's RBAC role or active/disabled status."""
    target = (await db.execute(select(User).where(User.id == target_user_id))).scalar_one_or_none()
    if target is None:
        raise AppError(
            code="USER_NOT_FOUND",
            message="The requested user could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if target.id == admin_user.id and (
        (payload.role is not None and payload.role != "admin")
        or (payload.status is not None and payload.status != "active")
    ):
        raise AppError(
            code="SELF_MODIFICATION_FORBIDDEN",
            message="Administrators cannot demote or disable their own account.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    changed: dict[str, str] = {}
    if payload.role is not None and payload.role != target.role:
        target.role = payload.role
        changed["role"] = payload.role
    if payload.status is not None and payload.status != target.status:
        target.status = payload.status
        changed["status"] = payload.status

    await record_audit_event(
        db,
        action="admin.user_updated",
        target_type="user",
        target_id=target.id,
        actor_user_id=admin_user.id,
        metadata=changed,
    )
    await db.commit()
    await db.refresh(target)

    case_count = int(
        (
            await db.execute(
                select(func.count())
                .select_from(Case)
                .where(Case.owner_user_id == target.id, Case.deleted_at.is_(None))
            )
        ).scalar_one()
    )

    return AdminUserResponse(
        id=target.id,
        email=target.email,
        display_name=target.display_name,
        role=target.role,  # type: ignore[arg-type]
        status=target.status,  # type: ignore[arg-type]
        cases_count=case_count,
        created_at=target.created_at,
        updated_at=target.updated_at,
    )


async def ingest_admin_legal_source(
    db: AsyncSession,
    *,
    admin_user: User,
    payload: AdminLegalSourceIngestRequest,
    embedder: EmbeddingProvider,
) -> LegalSourceVersionResponse:
    """Ingest a new official legal source or version into the RAG knowledge base."""
    version = await ingest_legal_source(
        db,
        LegalSourceInput(
            document_identifier=payload.document_identifier.strip(),
            canonical_title=payload.canonical_title.strip(),
            source_type=payload.source_type,
            issuing_authority=payload.issuing_authority.strip(),
            jurisdiction=payload.jurisdiction.strip(),
            canonical_url=payload.canonical_url.strip(),
            version_label=payload.version_label.strip(),
            published_at=payload.published_at,
            effective_from=payload.effective_from,
            effective_to=payload.effective_to,
            status=payload.status,
            reviewed_by=admin_user.email,
            review_notes=payload.review_notes or "",
            raw_text=payload.raw_text,
        ),
        embedder=embedder,
    )
    await record_audit_event(
        db,
        action="admin.legal_source_ingested",
        target_type="legal_source_version",
        target_id=version.id,
        actor_user_id=admin_user.id,
        metadata={"document_identifier": payload.document_identifier, "status": payload.status},
    )
    await db.commit()
    return LegalSourceVersionResponse(
        id=version.id,
        version_label=version.version_label,
        published_at=version.published_at,
        effective_from=version.effective_from,
        effective_to=version.effective_to,
        retrieved_at=version.retrieved_at,
        status=version.status,
        content_sha256=version.content_sha256,
        last_checked_at=version.last_checked_at,
        reviewed_by=version.reviewed_by,
    )


async def update_admin_legal_version(
    db: AsyncSession,
    *,
    admin_user: User,
    source_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: AdminLegalVersionUpdateRequest,
) -> LegalSourceVersionResponse:
    """Update lifecycle status (current/upcoming/superseded/withdrawn) on a legal version."""
    version = (
        await db.execute(
            select(LegalSourceVersion).where(
                LegalSourceVersion.id == version_id,
                LegalSourceVersion.legal_source_id == source_id,
            )
        )
    ).scalar_one_or_none()
    if version is None:
        raise AppError(
            code="LEGAL_VERSION_NOT_FOUND",
            message="The requested legal source version could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    version.status = payload.status
    version.reviewed_by = admin_user.email
    if payload.review_notes is not None:
        version.review_notes = payload.review_notes

    await record_audit_event(
        db,
        action="admin.legal_version_updated",
        target_type="legal_source_version",
        target_id=version.id,
        actor_user_id=admin_user.id,
        metadata={"status": payload.status},
    )
    await db.commit()
    await db.refresh(version)
    return LegalSourceVersionResponse(
        id=version.id,
        version_label=version.version_label,
        published_at=version.published_at,
        effective_from=version.effective_from,
        effective_to=version.effective_to,
        retrieved_at=version.retrieved_at,
        status=version.status,
        content_sha256=version.content_sha256,
        last_checked_at=version.last_checked_at,
        reviewed_by=version.reviewed_by,
    )


async def list_admin_jobs(
    db: AsyncSession,
    *,
    page: int = 1,
    per_page: int = 20,
    status_filter: str | None = None,
    job_type: str | None = None,
) -> tuple[list[AdminJobResponse], int]:
    """List background processing jobs for operational monitoring."""
    conditions = []
    if status_filter:
        conditions.append(ProcessingJob.status == status_filter)
    if job_type:
        conditions.append(ProcessingJob.job_type == job_type)

    total = int(
        (
            await db.execute(select(func.count()).select_from(ProcessingJob).where(*conditions))
        ).scalar_one()
    )
    offset = (page - 1) * per_page
    jobs = (
        (
            await db.execute(
                select(ProcessingJob)
                .where(*conditions)
                .order_by(ProcessingJob.created_at.desc())
                .offset(offset)
                .limit(per_page)
            )
        )
        .scalars()
        .all()
    )
    items = [
        AdminJobResponse(
            id=j.id,
            job_type=j.job_type,
            target_id=j.target_id,
            case_id=j.case_id,
            status=j.status,
            retry_count=j.retry_count,
            completed_units=j.completed_units,
            total_units=j.total_units,
            error=j.error,
            created_at=j.created_at,
            updated_at=j.updated_at,
        )
        for j in jobs
    ]
    return items, total


async def retry_admin_job(
    db: AsyncSession,
    *,
    admin_user: User,
    job_id: uuid.UUID,
) -> AdminJobResponse:
    """Retry a failed background job."""
    job = (
        await db.execute(select(ProcessingJob).where(ProcessingJob.id == job_id))
    ).scalar_one_or_none()
    if job is None:
        raise AppError(
            code="JOB_NOT_FOUND",
            message="The requested processing job could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if job.status != "failed":
        raise AppError(
            code="JOB_NOT_RETRYABLE",
            message="Only failed jobs can be retried.",
            status_code=status.HTTP_409_CONFLICT,
        )
    task_name = JOB_TYPE_TO_TASK.get(job.job_type)
    if task_name is None:
        raise AppError(
            code="UNSUPPORTED_JOB_TYPE",
            message=f"No worker handler registered for job type: {job.job_type}",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    job.status = "queued"
    job.retry_count += 1
    job.error = None
    await record_audit_event(
        db,
        action="admin.job_retried",
        target_type="processing_job",
        target_id=job.id,
        actor_user_id=admin_user.id,
        case_id=job.case_id,
        metadata={"retry_count": job.retry_count},
    )
    await db.commit()
    await db.refresh(job)

    await dispatch_existing_job(
        task_name=task_name,
        job_id=job.id,
        idempotency_key=f"{job.idempotency_key}:retry:{job.retry_count}",
        task_args=(str(job.target_id),),
    )

    return AdminJobResponse(
        id=job.id,
        job_type=job.job_type,
        target_id=job.target_id,
        case_id=job.case_id,
        status=job.status,
        retry_count=job.retry_count,
        completed_units=job.completed_units,
        total_units=job.total_units,
        error=job.error,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


async def list_admin_audit_events(
    db: AsyncSession,
    *,
    page: int = 1,
    per_page: int = 30,
    action: str | None = None,
    actor_user_id: uuid.UUID | None = None,
    target_type: str | None = None,
) -> tuple[list[AdminAuditEventResponse], int]:
    """List paginated security & operational audit events."""
    conditions = []
    if action:
        conditions.append(AuditEvent.action == action)
    if actor_user_id:
        conditions.append(AuditEvent.actor_user_id == actor_user_id)
    if target_type:
        conditions.append(AuditEvent.target_type == target_type)

    total = int(
        (
            await db.execute(select(func.count()).select_from(AuditEvent).where(*conditions))
        ).scalar_one()
    )
    offset = (page - 1) * per_page
    events = (
        (
            await db.execute(
                select(AuditEvent)
                .where(*conditions)
                .order_by(AuditEvent.created_at.desc())
                .offset(offset)
                .limit(per_page)
            )
        )
        .scalars()
        .all()
    )
    items = [
        AdminAuditEventResponse(
            id=e.id,
            actor_user_id=e.actor_user_id,
            case_id=e.case_id,
            action=e.action,
            target_type=e.target_type,
            target_id=e.target_id,
            outcome=e.outcome,
            request_id=e.request_id,
            metadata=e.metadata_json,
            created_at=e.created_at,
        )
        for e in events
    ]
    return items, total
