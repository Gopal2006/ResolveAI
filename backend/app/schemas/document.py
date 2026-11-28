"""Document upload and metadata schemas."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ALLOWED_UPLOAD_MEDIA_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "image/jpeg",
        "image/png",
        "text/plain",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "message/rfc822",
    }
)


class UploadIntentRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=3, max_length=128)
    size_bytes: int = Field(gt=0)


class UploadIntentResponse(BaseModel):
    document_id: uuid.UUID
    upload_url: str
    upload_method: Literal["PUT", "POST"] = "PUT"
    expires_at: datetime
    required_headers: dict[str, str]


class DocumentResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    original_filename: str
    detected_media_type: str | None
    size_bytes: int
    status: str
    uploaded_at: datetime
    extraction_status: str | None = None
    is_duplicate_of_id: uuid.UUID | None = None
    error_code: str | None = None
