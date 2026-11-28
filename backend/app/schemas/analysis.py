"""Analysis and citation API schemas."""

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

AnalysisStatusType = Literal["queued", "running", "succeeded", "failed", "cancelled"]
FindingClaimType = Literal[
    "user_statement",
    "document_fact",
    "legal_information",
    "inference",
    "unknown",
]


class AnalysisStartRequest(BaseModel):
    analysis_type: str = Field(default="case_assessment", max_length=64)
    include_draft: bool = False
    language: str = Field(default="en", max_length=16)


class AnalysisStartResponse(BaseModel):
    analysis_id: uuid.UUID
    status: AnalysisStatusType
    status_url: str


class FindingCitationSummary(BaseModel):
    id: uuid.UUID
    legal_source_version_id: uuid.UUID
    chunk_id: uuid.UUID
    quoted_span: str
    locator: dict[str, Any]
    citation_role: str
    verified: bool


class FindingResponse(BaseModel):
    id: uuid.UUID
    analysis_run_id: uuid.UUID
    category: str
    claim_type: FindingClaimType
    statement: str
    uncertainty: str | None
    counterpoints: list[Any] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    citations: list[FindingCitationSummary] = Field(default_factory=list)
    created_at: datetime


class AnalysisRunResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    status: AnalysisStatusType
    model_provider: str | None = None
    model_name_version: str | None = None
    summary: str | None = None
    missing_information: list[dict[str, Any]] | None = None
    next_steps: list[dict[str, Any]] | None = None
    limitations: list[str] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_code: str | None = None
    findings: list[FindingResponse] | None = None


class CitationResolutionResponse(BaseModel):
    id: uuid.UUID
    finding_id: uuid.UUID
    quoted_span: str
    locator: dict[str, Any]
    citation_role: str
    verified: bool
    verification_note: str | None
    source_title: str
    source_type: str
    issuing_authority: str
    canonical_url: str
    version_label: str
    effective_from: date | None
    effective_to: date | None
    version_status: str
    section_number: str | None
    passage_text: str
