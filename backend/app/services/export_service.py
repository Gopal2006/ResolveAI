"""Case summary, evidence index, and complaint-pack export service."""

import json
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings
from app.jobs.dispatcher import enqueue_job
from app.middleware.error_handler import AppError
from app.models.analysis import AnalysisRun, Finding
from app.models.case import Case
from app.models.document import Document
from app.models.draft import Draft, ExportJob
from app.models.event import CaseEvent
from app.models.fact import ExtractedFact
from app.models.user import User
from app.schemas.export import ExportCreateRequest, ExportStatusResponse
from app.services.audit_service import record_audit_event
from app.storage.base import StorageProvider


async def queue_case_export(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    payload: ExportCreateRequest,
) -> ExportStatusResponse:
    """Create an ExportJob and enqueue background generation."""
    export_job = ExportJob(
        case_id=case.id,
        requested_by_user_id=user.id,
        export_type=payload.type,
        status="queued",
    )
    db.add(export_job)
    await db.flush()

    await enqueue_job(
        db,
        job_type=f"export:{payload.type}",
        task_name="run_export_generation",
        target_id=export_job.id,
        case_id=case.id,
        idempotency_key=f"export:{export_job.id}",
        task_args=(str(export_job.id),),
    )
    await record_audit_event(
        db,
        action="export.queued",
        target_type="export_job",
        target_id=export_job.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"export_type": payload.type},
    )
    await db.commit()
    await db.refresh(export_job)

    return ExportStatusResponse(
        id=str(export_job.id),
        type=export_job.export_type,
        status="queued",
        progress=None,
        created_at=export_job.created_at,
        updated_at=export_job.updated_at,
        error=None,
        download_url=None,
    )


async def get_export_status(
    db: AsyncSession,
    *,
    case_id: uuid.UUID,
    export_id: uuid.UUID,
    storage: StorageProvider,
    settings: Settings,
) -> ExportStatusResponse:
    stmt = select(ExportJob).where(
        ExportJob.id == export_id, ExportJob.case_id == case_id
    )
    export_job = (await db.execute(stmt)).scalar_one_or_none()
    if export_job is None:
        raise AppError(
            code="EXPORT_NOT_FOUND",
            message="The requested export could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    download_url: str | None = None
    if export_job.status == "succeeded" and export_job.storage_key:
        download_url = await storage.generate_download_url(
            export_job.storage_key,
            expires_in=settings.export_download_expiry_seconds,
            filename=f"resolveai_{export_job.export_type}_{case_id}.json",
        )

    return ExportStatusResponse(
        id=str(export_job.id),
        type=export_job.export_type,
        status=export_job.status,  # type: ignore[arg-type]
        progress=None,
        created_at=export_job.created_at,
        updated_at=export_job.updated_at,
        error=export_job.error_message,
        download_url=download_url,
    )


async def generate_export_artifact(
    db: AsyncSession,
    *,
    export_id: uuid.UUID,
    storage: StorageProvider,
    settings: Settings,
) -> None:
    """Build export payload from verified case records and store privately."""
    export_job = (
        await db.execute(select(ExportJob).where(ExportJob.id == export_id))
    ).scalar_one_or_none()
    if export_job is None or export_job.status == "succeeded":
        return

    export_job.status = "running"
    await db.commit()

    try:
        case = (
            await db.execute(
                select(Case).where(Case.id == export_job.case_id, Case.deleted_at.is_(None))
            )
        ).scalar_one_or_none()
        if case is None:
            raise ValueError("Case no longer exists")

        docs = list(
            (
                await db.execute(
                    select(Document).where(
                        Document.case_id == case.id, Document.deleted_at.is_(None)
                    )
                )
            )
            .scalars()
            .all()
        )
        facts = list(
            (
                await db.execute(
                    select(ExtractedFact).where(ExtractedFact.case_id == case.id)
                )
            )
            .scalars()
            .all()
        )
        events = list(
            (
                await db.execute(
                    select(CaseEvent)
                    .where(CaseEvent.case_id == case.id)
                    .order_by(CaseEvent.event_at.asc().nullslast())
                )
            )
            .scalars()
            .all()
        )
        latest_analysis = (
            await db.execute(
                select(AnalysisRun)
                .options(selectinload(AnalysisRun.findings).selectinload(Finding.citations))
                .where(AnalysisRun.case_id == case.id, AnalysisRun.status == "succeeded")
                .order_by(AnalysisRun.completed_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        drafts = list(
            (
                await db.execute(
                    select(Draft)
                    .where(Draft.case_id == case.id)
                    .order_by(Draft.updated_at.desc())
                )
            )
            .scalars()
            .all()
        )

        payload: dict[str, object] = {
            "export_type": export_job.export_type,
            "generated_at": datetime.now(UTC).isoformat(),
            "disclaimer": (
                "Prepared by ResolveAI for consumer complaint organization. Review all facts, "
                "dates, and citations before external submission. Not legal advice."
            ),
            "case": {
                "id": str(case.id),
                "title": case.title,
                "category": case.category,
                "product_or_service": case.product_or_service,
                "seller_name": case.seller_name,
                "manufacturer_name": case.manufacturer_name,
                "purchase_date": case.purchase_date.isoformat() if case.purchase_date else None,
                "requested_outcome": case.requested_outcome,
                "issue_summary": case.issue_summary,
            },
            "evidence_index": [
                {
                    "document_id": str(d.id),
                    "filename": d.original_filename,
                    "media_type": d.detected_media_type,
                    "size_bytes": d.size_bytes,
                    "status": d.status,
                    "uploaded_at": d.uploaded_at.isoformat(),
                }
                for d in docs
            ],
            "facts": [
                {
                    "field_key": f.field_key,
                    "value": f.normalised_value if f.normalised_value is not None else f.raw_value,
                    "review_status": f.review_status,
                    "source_location": f.source_location,
                }
                for f in facts
            ],
            "timeline": [
                {
                    "event_type": e.event_type,
                    "event_at": e.event_at.isoformat() if e.event_at else None,
                    "precision": e.event_date_precision,
                    "actor": e.actor,
                    "origin": e.origin,
                    "confirmation_status": e.confirmation_status,
                    "description": e.description,
                }
                for e in events
            ],
        }

        if export_job.export_type in {"case_summary", "complaint_preparation_pack"} and latest_analysis:
            payload["latest_analysis"] = {
                "analysis_id": str(latest_analysis.id),
                "summary": latest_analysis.summary,
                "findings": [
                    {
                        "category": f.category,
                        "claim_type": f.claim_type,
                        "statement": f.statement,
                        "uncertainty": f.uncertainty,
                        "counterpoints": f.counterpoints,
                    }
                    for f in latest_analysis.findings
                ],
                "limitations": latest_analysis.limitations,
            }

        if export_job.export_type == "complaint_preparation_pack":
            payload["drafts"] = [
                {
                    "draft_type": dr.draft_type,
                    "tone": dr.tone,
                    "version": dr.version,
                    "body": dr.body,
                }
                for dr in drafts
            ]

        key = f"exports/{case.id}/{export_job.id}.json"
        raw = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        await storage.put_object(key, raw, "application/json")

        export_job.storage_key = key
        export_job.status = "succeeded"
        export_job.expires_at = datetime.now(UTC) + timedelta(
            seconds=settings.export_download_expiry_seconds
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        export_job.status = "failed"
        export_job.error_message = f"Export failed: {type(exc).__name__}"
        await db.commit()
