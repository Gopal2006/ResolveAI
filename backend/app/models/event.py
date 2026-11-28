"""CaseEvent and EvidenceLink ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONBType, TimestampMixin, UUIDCol, new_uuid, utc_now


class CaseEvent(Base, TimestampMixin):
    __tablename__ = "case_events"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    event_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    event_date_precision: Mapped[str] = mapped_column(
        String(32), default="date_only", nullable=False
    )
    actor: Mapped[str] = mapped_column(String(64), default="unknown", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    origin: Mapped[str] = mapped_column(String(32), default="extracted", nullable=False)
    confirmation_status: Mapped[str] = mapped_column(
        String(32), default="unreviewed", nullable=False
    )
    source_document_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDCol, ForeignKey("document_versions.id", ondelete="SET NULL"), nullable=True
    )
    source_location: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)

    case = relationship("Case", back_populates="events")


class EvidenceLink(Base):
    __tablename__ = "evidence_links"

    id: Mapped[uuid.UUID] = mapped_column(UUIDCol, primary_key=True, default=new_uuid)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(UUIDCol, nullable=False, index=True)
    document_version_id: Mapped[uuid.UUID] = mapped_column(
        UUIDCol, ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False
    )
    location: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    relationship_type: Mapped[str] = mapped_column(
        "relationship", String(32), default="supports", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
