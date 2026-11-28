"""Complaint and escalation draft schemas."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

DraftToneType = Literal["clear_and_firm", "polite", "formal"]


class DraftCreateRequest(BaseModel):
    draft_type: str = Field(min_length=1, max_length=64)
    analysis_id: uuid.UUID
    tone: DraftToneType = "clear_and_firm"
    language: str = Field(default="en", max_length=16)


class DraftUpdateRequest(BaseModel):
    body: str = Field(min_length=1, max_length=30000)


class DraftResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    analysis_run_id: uuid.UUID | None = None
    draft_type: str
    tone: str
    language: str
    body: str
    version: int
    status: str
    created_at: datetime
    updated_at: datetime
