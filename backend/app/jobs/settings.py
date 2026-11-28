"""arq WorkerSettings configuration."""

from arq.connections import RedisSettings

from app.config import get_settings
from app.jobs.tasks import (
    run_case_analysis,
    run_case_deletion,
    run_document_deletion,
    run_document_extraction,
    run_export_generation,
)


class WorkerSettings:
    """Run via: arq app.jobs.settings.WorkerSettings"""

    functions = [
        run_document_extraction,
        run_case_analysis,
        run_export_generation,
        run_document_deletion,
        run_case_deletion,
    ]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_jobs = 10
    job_timeout = 300
