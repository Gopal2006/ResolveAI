"""Job enqueueing abstraction backed by PostgreSQL ProcessingJob + Redis arq (with local async fallback)."""

import asyncio
import logging
import uuid
from collections.abc import Callable, Coroutine
from typing import Any, cast

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.job import ProcessingJob

logger = logging.getLogger(__name__)

_arq_pool_override: Any | None = None
_background_tasks: set[asyncio.Task[Any]] = set()


def set_arq_pool(pool: Any | None) -> None:
    """Override arq pool (for testing)."""
    global _arq_pool_override
    _arq_pool_override = pool


async def _get_arq_pool() -> ArqRedis:
    if _arq_pool_override is not None:
        return cast(ArqRedis, _arq_pool_override)
    settings = get_settings()
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    redis_settings.conn_timeout = 1
    return await create_pool(redis_settings)


def _get_local_task_callable(
    task_name: str,
) -> Callable[..., Coroutine[Any, Any, None]] | None:
    from app.jobs import tasks

    mapping: dict[str, Callable[..., Coroutine[Any, Any, None]]] = {
        "run_document_extraction": tasks.run_document_extraction,
        "run_case_analysis": tasks.run_case_analysis,
        "run_export_generation": tasks.run_export_generation,
        "run_document_deletion": tasks.run_document_deletion,
        "run_case_deletion": tasks.run_case_deletion,
    }
    return mapping.get(task_name)


def _schedule_in_process_task(
    task_name: str, job_id: str, task_args: tuple[Any, ...]
) -> None:
    """Run an arq task in-process via asyncio when Redis/arq is unavailable in dev."""
    task_fn = _get_local_task_callable(task_name)
    if task_fn is None:
        logger.warning("No local fallback handler for task %s", task_name)
        return

    async def _runner() -> None:
        # Yield briefly so the caller's DB commit completes before the worker reads the row.
        await asyncio.sleep(0.05)
        try:
            await task_fn({}, job_id, *task_args)
        except Exception:
            logger.exception("In-process background task %s (%s) failed", task_name, job_id)

    task = asyncio.create_task(_runner())
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


async def dispatch_existing_job(
    *,
    task_name: str,
    job_id: uuid.UUID,
    idempotency_key: str,
    task_args: tuple[Any, ...] = (),
) -> None:
    """Dispatch an existing ProcessingJob (e.g. manual admin retry) to arq or local fallback."""
    settings = get_settings()
    if _arq_pool_override is not None:
        pool = cast(ArqRedis, _arq_pool_override)
        await pool.enqueue_job(task_name, str(job_id), *task_args, _job_id=idempotency_key)
        return

    if settings.redis_url.startswith("memory://") and not settings.is_production:
        _schedule_in_process_task(task_name, str(job_id), task_args)
        return

    try:
        pool = await _get_arq_pool()
    except (RedisError, OSError):
        if settings.is_production:
            raise
        _schedule_in_process_task(task_name, str(job_id), task_args)
        return

    try:
        await pool.enqueue_job(task_name, str(job_id), *task_args, _job_id=idempotency_key)
    finally:
        await pool.aclose()


async def enqueue_job(
    db: AsyncSession,
    *,
    job_type: str,
    task_name: str,
    target_id: uuid.UUID,
    idempotency_key: str,
    case_id: uuid.UUID | None = None,
    task_args: tuple[Any, ...] = (),
) -> ProcessingJob:
    """Idempotently create a ProcessingJob record and dispatch it to Redis arq."""
    existing = await db.execute(
        select(ProcessingJob).where(ProcessingJob.idempotency_key == idempotency_key)
    )
    job = existing.scalar_one_or_none()
    if job is not None:
        return job

    job = ProcessingJob(
        job_type=job_type,
        target_id=target_id,
        case_id=case_id,
        idempotency_key=idempotency_key,
        status="queued",
    )
    db.add(job)
    await db.flush()

    settings = get_settings()
    if _arq_pool_override is None and settings.redis_url.startswith("memory://") and not settings.is_production:
        _schedule_in_process_task(task_name, str(job.id), task_args)
        return job

    try:
        pool = await _get_arq_pool()
    except (RedisError, OSError) as exc:
        if settings.is_production:
            raise
        logger.warning(
            "Redis/arq unreachable (%s); running %s in-process for %s mode.",
            type(exc).__name__,
            task_name,
            settings.environment,
        )
        _schedule_in_process_task(task_name, str(job.id), task_args)
        return job

    try:
        await pool.enqueue_job(task_name, str(job.id), *task_args, _job_id=idempotency_key)
    finally:
        if _arq_pool_override is None:
            await pool.aclose()

    return job
