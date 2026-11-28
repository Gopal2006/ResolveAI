"""Document, version, page, and chunk ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    EmbeddingVectorType,
    JSONBType,
    TSVectorType,
    UUIDCol,
    new_uuid,
    utc_now,
)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    uploaded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    declared_media_type: Mapped[str] = mapped_column(String(128), nullable=False)
    detected_media_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="quarantined", nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(UUIDCol, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    case = relationship("Case", back_populates="documents")
    versions = relationship(
        "DocumentVersion",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentVersion.version_number.desc()",
    )


class DocumentVersion(Base):
    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint("document_id", "version_number", name="uq_document_version_num"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    extraction_tool: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extraction_tool_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    language_detected: Mapped[str | None] = mapped_column(String(32), nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    document = relationship("Document", back_populates="versions")
    pages = relationship(
        "DocumentPage",
        back_populates="document_version",
        cascade="all, delete-orphan",
        order_by="DocumentPage.page_number",
    )
    chunks = relationship(
        "DocumentChunk", back_populates="document_version", cascade="all, delete-orphan"
    )


class DocumentPage(Base):
    __tablename__ = "document_pages"
    __table_args__ = (
        UniqueConstraint("document_version_id", "page_number", name="uq_doc_version_page"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    document_version_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(32), nullable=False)
    quality_metadata: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)

    document_version = relationship("DocumentVersion", back_populates="pages")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_version_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    locator: Mapped[dict] = mapped_column(JSONBType, nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVectorType, nullable=True)
    text_search_document: Mapped[str | None] = mapped_column(TSVectorType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    document_version = relationship("DocumentVersion", back_populates="chunks")
