"""Base declarative class and cross-dialect PostgreSQL/SQLite column types."""

import uuid
from datetime import UTC, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def new_uuid() -> uuid.UUID:
    """Generate a new random UUIDv4."""
    return uuid.uuid4()


# Cross-dialect types: native PostgreSQL types in prod, JSON/Text in SQLite tests
JSONBType: Any = JSONB().with_variant(JSON(), "sqlite")
TSVectorType: Any = TSVECTOR().with_variant(Text(), "sqlite")
EmbeddingVectorType: Any = Vector(384).with_variant(JSON(), "sqlite")


class Base(DeclarativeBase):
    """Base ORM class for all ResolveAI tables."""

    pass


class TimestampMixin:
    """Standard created_at / updated_at UTC timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


UUIDPK = uuid.UUID
UUIDCol = Uuid(as_uuid=True)
