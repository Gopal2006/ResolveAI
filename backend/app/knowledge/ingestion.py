"""Legal source ingestion, versioning, and embedding pipeline."""

import hashlib
from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.ai.embeddings.base import EmbeddingProvider
from app.knowledge.chunker import chunk_legal_document, normalize_legal_text
from app.models.legal_source import LegalSource, LegalSourceChunk, LegalSourceVersion


@dataclass(frozen=True)
class LegalSourceInput:
    document_identifier: str
    canonical_title: str
    source_type: str  # act | rule | regulation | notification | official_guidance | portal
    issuing_authority: str
    jurisdiction: str
    canonical_url: str
    version_label: str
    published_at: date | None
    effective_from: date | None
    effective_to: date | None
    status: str  # current | upcoming | superseded | withdrawn | historical | under_review
    reviewed_by: str
    review_notes: str
    raw_text: str


async def ingest_legal_source(
    db: AsyncSession,
    source_input: LegalSourceInput,
    *,
    embedder: EmbeddingProvider | None = None,
) -> LegalSourceVersion:
    """Idempotently ingest a legal source version, chunk it, and generate embeddings."""
    normalized_text = normalize_legal_text(source_input.raw_text)
    if not normalized_text:
        raise ValueError(f"Legal source {source_input.document_identifier} has empty text.")

    content_sha256 = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()

    stmt = select(LegalSource).where(
        LegalSource.document_identifier == source_input.document_identifier
    )
    source = (await db.execute(stmt)).scalar_one_or_none()
    if source is None:
        source = LegalSource(
            canonical_title=source_input.canonical_title,
            source_type=source_input.source_type,
            issuing_authority=source_input.issuing_authority,
            jurisdiction=source_input.jurisdiction,
            canonical_url=source_input.canonical_url,
            document_identifier=source_input.document_identifier,
            review_status="approved",
        )
        db.add(source)
        await db.flush()

    ver_stmt = select(LegalSourceVersion).where(
        LegalSourceVersion.legal_source_id == source.id,
        LegalSourceVersion.content_sha256 == content_sha256,
    )
    existing_version = (await db.execute(ver_stmt)).scalar_one_or_none()
    if existing_version is not None:
        return existing_version

    # If ingesting a new 'current' version, mark prior 'current' version as 'superseded'
    supersedes_id = None
    if source_input.status == "current":
        prev_stmt = select(LegalSourceVersion).where(
            LegalSourceVersion.legal_source_id == source.id,
            LegalSourceVersion.status == "current",
        )
        prev_current = (await db.execute(prev_stmt)).scalar_one_or_none()
        if prev_current is not None:
            prev_current.status = "superseded"
            if source_input.effective_from is not None:
                prev_current.effective_to = source_input.effective_from
            supersedes_id = prev_current.id

    now = datetime.now(UTC)
    version = LegalSourceVersion(
        legal_source_id=source.id,
        version_label=source_input.version_label,
        published_at=source_input.published_at,
        effective_from=source_input.effective_from,
        effective_to=source_input.effective_to,
        retrieved_at=now,
        status=source_input.status,
        supersedes_version_id=supersedes_id,
        content_sha256=content_sha256,
        last_checked_at=now,
        reviewed_by=source_input.reviewed_by,
        review_notes=source_input.review_notes,
    )
    db.add(version)
    await db.flush()

    chunks = chunk_legal_document(
        normalized_text,
        document_identifier=source_input.document_identifier,
    )
    provider = embedder or get_embedding_provider()
    vectors = await provider.embed_texts([c.text for c in chunks]) if chunks else []

    is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"
    for idx, chunk in enumerate(chunks):
        vec = vectors[idx] if idx < len(vectors) else None
        db.add(
            LegalSourceChunk(
                source_version_id=version.id,
                section_number=chunk.section_number,
                heading=chunk.heading,
                locator=chunk.locator,
                text=chunk.text,
                token_count=chunk.token_count,
                embedding_model=provider.model_name,
                embedding=vec,
                text_search_document=func.to_tsvector("english", chunk.text) if is_postgres else chunk.text,
            )
        )

    await db.commit()
    await db.refresh(version)
    return version
