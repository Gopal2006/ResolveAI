"""Extracted fact and review schemas."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

FactReviewStatusType = Literal["unreviewed", "confirmed", "corrected", "rejected"]


class FactReviewRequest(BaseModel):
    review_status: Literal["confirmed", "corrected", "rejected"]
    value: Any | None = None
    correction_note: str | None = Field(default=None, max_length=1000)


class ExtractedFactResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    document_version_id: uuid.UUID | None
    field_key: str
    raw_value: Any
    normalised_value: Any
    source_location: dict[str, Any] | None
    extraction_method: str
    extraction_confidence: float | None
    review_status: str
    reviewed_at: datetime | None
    correction_note: str | None = None
    created_at: datetime
