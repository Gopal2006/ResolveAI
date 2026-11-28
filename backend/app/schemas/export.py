"""Export job request and response schemas."""

from typing import Literal

from pydantic import BaseModel

from app.schemas.common import JobStatusResponse

ExportKindType = Literal["case_summary", "evidence_index", "complaint_preparation_pack"]


class ExportCreateRequest(BaseModel):
    type: ExportKindType


class ExportStatusResponse(JobStatusResponse):
    download_url: str | None = None
