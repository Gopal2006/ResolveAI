"""ExtractedFact and immutable FactRevision ORM models."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONBType, UUIDCol, new_uuid, utc_now


class ExtractedFact(Base):
    __tablename__ = "extracted_facts"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDCol, ForeignKey("document_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    field_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    raw_value: Mapped[Any] = mapped_column(JSONBType, nullable=False)
    normalised_value: Mapped[Any] = mapped_column(JSONBType, nullable=True)
    source_location: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False)
    extraction_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="unreviewed", nullable=False)
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDCol, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    correction_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    case = relationship("Case", back_populates="facts")
    revisions = relationship(
        "FactRevision", back_populates="fact", cascade="all, delete-orphan"
    )


class FactRevision(Base):
    """Immutable audit log of user confirmations, corrections, and rejections."""

    __tablename__ = "fact_revisions"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    fact_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("extracted_facts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    previous_value: Mapped[Any] = mapped_column(JSONBType, nullable=True)
    new_value: Mapped[Any] = mapped_column(JSONBType, nullable=True)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    correction_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    fact = relationship("ExtractedFact", back_populates="revisions")
