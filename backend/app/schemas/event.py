"""Timeline event schemas."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

EventDatePrecisionType = Literal["exact", "date_only", "month_only", "approximate", "unknown"]
EventConfirmationStatusType = Literal["unreviewed", "confirmed", "corrected", "disputed"]


class CaseEventCreateRequest(BaseModel):
    event_type: str = Field(min_length=1, max_length=64)
    event_at: datetime | None = None
    event_date_precision: EventDatePrecisionType = "date_only"
    actor: str = Field(default="consumer", min_length=1, max_length=64)
    description: str = Field(min_length=3, max_length=2000)

    @field_validator("event_at", mode="before")
    @classmethod
    def parse_flexible_date(cls, value: object) -> object:
        if value == "" or value is None:
            return None
        if isinstance(value, str) and len(value) == 10:
            return f"{value}T00:00:00Z"
        return value


class CaseEventUpdateRequest(BaseModel):
    event_type: str | None = Field(default=None, min_length=1, max_length=64)
    event_at: datetime | None = None
    event_date_precision: EventDatePrecisionType | None = None
    actor: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, min_length=3, max_length=2000)
    confirmation_status: EventConfirmationStatusType | None = None

    @field_validator("event_at", mode="before")
    @classmethod
    def parse_flexible_date(cls, value: object) -> object:
        if value == "" or value is None:
            return None
        if isinstance(value, str) and len(value) == 10:
            return f"{value}T00:00:00Z"
        return value


class CaseEventResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    event_type: str
    event_at: datetime | None
    event_date_precision: str
    actor: str
    description: str
    origin: str
    confirmation_status: str
    source_location: dict[str, Any] | None = None
    has_conflict: bool = False
    created_at: datetime
    updated_at: datetime
