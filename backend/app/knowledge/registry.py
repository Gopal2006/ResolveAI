"""Legal source registry queries and effective-date checks."""

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.legal_source import LegalSource, LegalSourceVersion
from app.schemas.legal import LegalSourceResponse, LegalSourceVersionResponse


def is_version_effective_on(version: LegalSourceVersion, on_date: date) -> bool:
    """Return True if a legal source version is in force on the specified date."""
    if version.status in {"upcoming", "withdrawn", "under_review"}:
        return False
    if version.effective_from and on_date < version.effective_from:
        return False
    if version.effective_to and on_date > version.effective_to:
        return False
    return version.status in {"current", "superseded", "historical"}


async def list_legal_sources(db: AsyncSession) -> list[LegalSourceResponse]:
    stmt = (
        select(LegalSource)
        .options(selectinload(LegalSource.versions))
        .where(LegalSource.review_status == "approved")
        .order_by(LegalSource.canonical_title.asc())
    )
    sources = (await db.execute(stmt)).scalars().all()
    return [
        LegalSourceResponse(
            id=s.id,
            canonical_title=s.canonical_title,
            source_type=s.source_type,
            issuing_authority=s.issuing_authority,
            jurisdiction=s.jurisdiction,
            canonical_url=s.canonical_url,
            document_identifier=s.document_identifier,
            review_status=s.review_status,
            versions=[
                LegalSourceVersionResponse(
                    id=v.id,
                    version_label=v.version_label,
                    published_at=v.published_at,
                    effective_from=v.effective_from,
                    effective_to=v.effective_to,
                    retrieved_at=v.retrieved_at,
                    status=v.status,
                    content_sha256=v.content_sha256,
                    last_checked_at=v.last_checked_at,
                    reviewed_by=v.reviewed_by,
                )
                for v in s.versions
            ],
        )
        for s in sources
    ]


async def get_legal_source_by_id(
    db: AsyncSession, source_id: uuid.UUID
) -> LegalSourceResponse | None:
    stmt = (
        select(LegalSource)
        .options(selectinload(LegalSource.versions))
        .where(LegalSource.id == source_id)
    )
    s = (await db.execute(stmt)).scalar_one_or_none()
    if s is None:
        return None
    return LegalSourceResponse(
        id=s.id,
        canonical_title=s.canonical_title,
        source_type=s.source_type,
        issuing_authority=s.issuing_authority,
        jurisdiction=s.jurisdiction,
        canonical_url=s.canonical_url,
        document_identifier=s.document_identifier,
        review_status=s.review_status,
        versions=[
            LegalSourceVersionResponse(
                id=v.id,
                version_label=v.version_label,
                published_at=v.published_at,
                effective_from=v.effective_from,
                effective_to=v.effective_to,
                retrieved_at=v.retrieved_at,
                status=v.status,
                content_sha256=v.content_sha256,
                last_checked_at=v.last_checked_at,
                reviewed_by=v.reviewed_by,
            )
            for v in s.versions
        ],
    )
