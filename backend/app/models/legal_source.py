"""Legal source registry, versioning, and chunk ORM models."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    EmbeddingVectorType,
    JSONBType,
    TimestampMixin,
    TSVectorType,
    UUIDCol,
    new_uuid,
    utc_now,
)


class LegalSource(Base, TimestampMixin):
    __tablename__ = "legal_sources"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    canonical_title: Mapped[str] = mapped_column(String(512), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    issuing_authority: Mapped[str] = mapped_column(String(255), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(64), default="India", nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    document_identifier: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False, index=True
    )
    review_status: Mapped[str] = mapped_column(String(32), default="approved", nullable=False)

    versions = relationship(
        "LegalSourceVersion", back_populates="legal_source", cascade="all, delete-orphan"
    )


class LegalSourceVersion(Base):
    __tablename__ = "legal_source_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    legal_source_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("legal_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(128), nullable=False)
    published_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="current", nullable=False, index=True)
    supersedes_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDCol, ForeignKey("legal_source_versions.id", ondelete="SET NULL"), nullable=True
    )
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    last_checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    reviewed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    legal_source = relationship("LegalSource", back_populates="versions")
    chunks = relationship(
        "LegalSourceChunk", back_populates="source_version", cascade="all, delete-orphan"
    )


class LegalSourceChunk(Base):
    __tablename__ = "legal_source_chunks"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    source_version_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("legal_source_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    section_number: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    heading: Mapped[str | None] = mapped_column(String(512), nullable=True)
    locator: Mapped[dict] = mapped_column(JSONBType, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVectorType, nullable=True)
    text_search_document: Mapped[str | None] = mapped_column(TSVectorType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    source_version = relationship("LegalSourceVersion", back_populates="chunks")
