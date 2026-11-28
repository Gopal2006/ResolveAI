"""Legal source registry and version schemas."""

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel


class LegalSourceVersionResponse(BaseModel):
    id: uuid.UUID
    version_label: str
    published_at: date | None
    effective_from: date | None
    effective_to: date | None
    retrieved_at: datetime
    status: str
    content_sha256: str
    last_checked_at: datetime
    reviewed_by: str | None


class LegalSourceResponse(BaseModel):
    id: uuid.UUID
    canonical_title: str
    source_type: str
    issuing_authority: str
    jurisdiction: str
    canonical_url: str
    document_identifier: str
    review_status: str
    versions: list[LegalSourceVersionResponse] = []


class LegalChunkResponse(BaseModel):
    id: uuid.UUID
    source_version_id: uuid.UUID
    section_number: str | None
    heading: str | None
    locator: dict[str, Any]
    text: str
