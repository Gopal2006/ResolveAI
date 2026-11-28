"""Job enqueueing abstraction backed by PostgreSQL ProcessingJob + Redis arq."""

import uuid
from typing import Any, cast

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.job import ProcessingJob

_arq_pool_override: Any | None = None


def set_arq_pool(pool: Any | None) -> None:
    """Override arq pool (for testing)."""
    global _arq_pool_override
    _arq_pool_override = pool


async def _get_arq_pool() -> ArqRedis:
    if _arq_pool_override is not None:
        return cast(ArqRedis, _arq_pool_override)
    settings = get_settings()
    return await create_pool(RedisSettings.from_dsn(settings.redis_url))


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

    pool = await _get_arq_pool()
    try:
        await pool.enqueue_job(task_name, str(job.id), *task_args, _job_id=idempotency_key)
    finally:
        if _arq_pool_override is None:
            await pool.aclose()

    return job
