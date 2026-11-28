"""AnalysisRun, Finding, LegalCitation, and AnalysisRetrieval ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONBType, UUIDCol, new_uuid, utc_now


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requested_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False, index=True)
    analysis_type: Mapped[str] = mapped_column(
        String(64), default="case_assessment", nullable=False
    )
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    model_provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_name_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    prompt_version: Mapped[str] = mapped_column(String(64), default="v1.0", nullable=False)
    retrieval_config_version: Mapped[str] = mapped_column(
        String(64), default="hybrid_rrf_v1", nullable=False
    )
    embedding_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source_snapshot: Mapped[dict | list | None] = mapped_column(JSONBType, nullable=True)
    fact_snapshot_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    missing_information: Mapped[list | None] = mapped_column(JSONBType, nullable=True)
    next_steps: Mapped[list | None] = mapped_column(JSONBType, nullable=True)
    limitations: Mapped[list | None] = mapped_column(JSONBType, nullable=True)
    token_usage: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    case = relationship("Case", back_populates="analysis_runs")
    findings = relationship(
        "Finding", back_populates="analysis_run", cascade="all, delete-orphan"
    )
    retrievals = relationship(
        "AnalysisRetrieval", back_populates="analysis_run", cascade="all, delete-orphan"
    )


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    claim_type: Mapped[str] = mapped_column(String(32), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    uncertainty: Mapped[str | None] = mapped_column(Text, nullable=True)
    counterpoints: Mapped[list] = mapped_column(JSONBType, default=list, nullable=False)
    evidence_refs: Mapped[list] = mapped_column(JSONBType, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    analysis_run = relationship("AnalysisRun", back_populates="findings")
    citations = relationship(
        "LegalCitation", back_populates="finding", cascade="all, delete-orphan"
    )


class LegalCitation(Base):
    __tablename__ = "legal_citations"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    legal_source_version_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("legal_source_versions.id", ondelete="CASCADE"), nullable=False
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("legal_source_chunks.id", ondelete="CASCADE"), nullable=False
    )
    quoted_span: Mapped[str] = mapped_column(Text, nullable=False)
    locator: Mapped[dict] = mapped_column(JSONBType, nullable=False)
    citation_role: Mapped[str] = mapped_column(
        String(64), default="primary_authority", nullable=False
    )
    verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verification_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    finding = relationship("Finding", back_populates="citations")


class AnalysisRetrieval(Base):
    __tablename__ = "analysis_retrievals"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    query_category: Mapped[str] = mapped_column(String(64), nullable=False)
    source_domain: Mapped[str] = mapped_column(String(32), nullable=False)  # legal | evidence
    chunk_id: Mapped[uuid.UUID] = mapped_column(UUIDCol, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    score_metadata: Mapped[dict] = mapped_column(JSONBType, nullable=False)

    analysis_run = relationship("AnalysisRun", back_populates="retrievals")
