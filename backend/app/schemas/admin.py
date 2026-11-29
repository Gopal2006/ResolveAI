"""Admin dashboard, RBAC user management, legal curation, jobs, and audit schemas."""

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field

UserRoleType = Literal["consumer", "admin"]
UserStatusType = Literal["active", "disabled"]
LegalVersionStatusType = Literal["current", "upcoming", "superseded", "withdrawn"]
LegalSourceType = Literal["act", "rule", "regulation", "guideline", "notification", "procedural"]


class AdminUserCounts(BaseModel):
    total: int
    active: int
    disabled: int
    admins: int
    consumers: int


class AdminCaseCounts(BaseModel):
    total: int
    draft: int
    active: int
    waiting: int
    resolved: int
    closed: int
    archived: int


class AdminDocumentCounts(BaseModel):
    total: int
    ready: int
    processing: int
    failed: int


class AdminAnalysisCounts(BaseModel):
    total: int
    succeeded: int
    failed: int
    queued_or_running: int


class AdminJobCounts(BaseModel):
    queued: int
    running: int
    succeeded: int
    failed: int


class AdminLegalSourceCounts(BaseModel):
    sources_count: int
    current_versions_count: int
    upcoming_versions_count: int
    chunks_count: int


class AdminOverviewResponse(BaseModel):
    users: AdminUserCounts
    cases: AdminCaseCounts
    documents: AdminDocumentCounts
    analyses: AdminAnalysisCounts
    jobs: AdminJobCounts
    legal_sources: AdminLegalSourceCounts


class AdminUserResponse(BaseModel):
    id: uuid.UUID
    email: EmailStr
    display_name: str
    role: UserRoleType
    status: UserStatusType
    cases_count: int = 0
    created_at: datetime
    updated_at: datetime


class AdminUserUpdateRequest(BaseModel):
    role: UserRoleType | None = None
    status: UserStatusType | None = None


class AdminLegalSourceIngestRequest(BaseModel):
    document_identifier: str = Field(min_length=2, max_length=128)
    canonical_title: str = Field(min_length=3, max_length=512)
    source_type: LegalSourceType
    issuing_authority: str = Field(min_length=2, max_length=255)
    jurisdiction: str = Field(default="India", max_length=64)
    canonical_url: str = Field(min_length=5, max_length=1024)
    version_label: str = Field(min_length=1, max_length=128)
    published_at: date | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    status: LegalVersionStatusType = "current"
    review_notes: str | None = Field(default=None, max_length=2000)
    raw_text: str = Field(min_length=20)


class AdminLegalVersionUpdateRequest(BaseModel):
    status: LegalVersionStatusType
    review_notes: str | None = Field(default=None, max_length=2000)


class AdminJobResponse(BaseModel):
    id: uuid.UUID
    job_type: str
    target_id: uuid.UUID
    case_id: uuid.UUID | None
    status: str
    retry_count: int
    completed_units: int | None
    total_units: int | None
    error: str | None
    created_at: datetime
    updated_at: datetime


class AdminAuditEventResponse(BaseModel):
    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    case_id: uuid.UUID | None
    action: str
    target_type: str
    target_id: str
    outcome: str
    request_id: str | None
    metadata: dict[str, Any] | None = None
    created_at: datetime
