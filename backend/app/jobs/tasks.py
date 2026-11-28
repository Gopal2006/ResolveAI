"""Redis arq background worker task implementations."""

import logging
import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.analysis.case_analyzer import execute_case_analysis
from app.config import get_settings
from app.database import get_session_factory
from app.document_processing.pipeline import process_document_version
from app.models.case import Case
from app.models.document import Document, DocumentChunk, DocumentVersion
from app.models.draft import ExportJob
from app.models.event import EvidenceLink
from app.models.job import ProcessingJob
from app.services.audit_service import record_audit_event
from app.services.export_service import generate_export_artifact
from app.storage import get_storage_provider

logger = logging.getLogger(__name__)


async def _mark_job(
    db: AsyncSession, job_id: uuid.UUID, *, status: str, error: str | None = None
) -> None:
    job = (
        await db.execute(select(ProcessingJob).where(ProcessingJob.id == job_id))
    ).scalar_one_or_none()
    if job is not None:
        job.status = status
        job.error = error
        await db.commit()


async def run_document_extraction(ctx: dict[str, Any], job_id_str: str, doc_version_id_str: str) -> None:
    job_id = uuid.UUID(job_id_str)
    doc_version_id = uuid.UUID(doc_version_id_str)
    factory = get_session_factory()
    async with factory() as db:
        await _mark_job(db, job_id, status="running")
        try:
            await process_document_version(db, document_version_id=doc_version_id)
            await _mark_job(db, job_id, status="succeeded")
        except Exception as exc:
            logger.exception("Worker extraction error job=%s err=%s", job_id, type(exc).__name__)
            await _mark_job(db, job_id, status="failed", error=type(exc).__name__)


async def run_case_analysis(ctx: dict[str, Any], job_id_str: str, analysis_id_str: str) -> None:
    job_id = uuid.UUID(job_id_str)
    analysis_id = uuid.UUID(analysis_id_str)
    factory = get_session_factory()
    async with factory() as db:
        await _mark_job(db, job_id, status="running")
        try:
            run = await execute_case_analysis(db, analysis_run_id=analysis_id)
            final_status = "succeeded" if run.status == "succeeded" else "failed"
            await _mark_job(db, job_id, status=final_status, error=run.error_code)
        except Exception as exc:
            logger.exception("Worker analysis error job=%s err=%s", job_id, type(exc).__name__)
            await _mark_job(db, job_id, status="failed", error=type(exc).__name__)


async def run_export_generation(ctx: dict[str, Any], job_id_str: str, export_id_str: str) -> None:
    job_id = uuid.UUID(job_id_str)
    export_id = uuid.UUID(export_id_str)
    factory = get_session_factory()
    storage = get_storage_provider()
    settings = get_settings()
    async with factory() as db:
        await _mark_job(db, job_id, status="running")
        try:
            await generate_export_artifact(
                db, export_id=export_id, storage=storage, settings=settings
            )
            await _mark_job(db, job_id, status="succeeded")
        except Exception as exc:
            logger.exception("Worker export error job=%s err=%s", job_id, type(exc).__name__)
            await _mark_job(db, job_id, status="failed", error=type(exc).__name__)


async def run_document_deletion(ctx: dict[str, Any], job_id_str: str, document_id_str: str) -> None:
    """Delete storage object, derived chunks/pages/versions, and document row."""
    job_id = uuid.UUID(job_id_str)
    document_id = uuid.UUID(document_id_str)
    factory = get_session_factory()
    storage = get_storage_provider()

    async with factory() as db:
        await _mark_job(db, job_id, status="running")
        try:
            doc = (
                await db.execute(select(Document).where(Document.id == document_id))
            ).scalar_one_or_none()
            if doc is not None:
                versions = (
                    await db.execute(
                        select(DocumentVersion).where(DocumentVersion.document_id == doc.id)
                    )
                ).scalars().all()
                version_ids = [v.id for v in versions]
                keys_to_delete = {doc.storage_key, *(v.storage_key for v in versions)}
                for key in keys_to_delete:
                    await storage.delete_object(key)

                if version_ids:
                    await db.execute(
                        delete(EvidenceLink).where(EvidenceLink.document_version_id.in_(version_ids))
                    )
                    await db.execute(
                        delete(DocumentChunk).where(DocumentChunk.document_version_id.in_(version_ids))
                    )
                case_id = doc.case_id
                await db.delete(doc)
                await record_audit_event(
                    db,
                    action="document.deleted",
                    target_type="document",
                    target_id=document_id,
                    case_id=case_id,
                )
                await db.commit()
            await _mark_job(db, job_id, status="succeeded")
        except Exception as exc:
            logger.exception("Worker document deletion error job=%s err=%s", job_id, type(exc).__name__)
            await _mark_job(db, job_id, status="failed", error=type(exc).__name__)


async def run_case_deletion(ctx: dict[str, Any], job_id_str: str, case_id_str: str) -> None:
    """Cascade delete all case files, exports, chunks, facts, analyses, and case record."""
    job_id = uuid.UUID(job_id_str)
    case_id = uuid.UUID(case_id_str)
    factory = get_session_factory()
    storage = get_storage_provider()

    async with factory() as db:
        await _mark_job(db, job_id, status="running")
        try:
            docs = (
                await db.execute(select(Document).where(Document.case_id == case_id))
            ).scalars().all()
            exports = (
                await db.execute(select(ExportJob).where(ExportJob.case_id == case_id))
            ).scalars().all()

            for doc in docs:
                await storage.delete_object(doc.storage_key)
            for exp in exports:
                if exp.storage_key:
                    await storage.delete_object(exp.storage_key)

            await db.execute(delete(DocumentChunk).where(DocumentChunk.case_id == case_id))
            await db.execute(delete(EvidenceLink).where(EvidenceLink.case_id == case_id))
            await db.execute(delete(ExportJob).where(ExportJob.case_id == case_id))
            case = (await db.execute(select(Case).where(Case.id == case_id))).scalar_one_or_none()
            if case is not None:
                await db.delete(case)

            await record_audit_event(
                db,
                action="case.deleted",
                target_type="case",
                target_id=case_id,
                case_id=case_id,
            )
            await db.commit()
            await _mark_job(db, job_id, status="succeeded")
        except Exception as exc:
            logger.exception("Worker case deletion error job=%s err=%s", job_id, type(exc).__name__)
            await _mark_job(db, job_id, status="failed", error=type(exc).__name__)
