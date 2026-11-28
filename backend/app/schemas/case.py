"""Case request and response schemas compatible with frontend types."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

CaseStatusType = Literal["draft", "active", "waiting", "resolved", "closed", "archived"]
RequestedOutcomeType = Literal[
    "repair_or_replacement",
    "refund",
    "service_completion",
    "explanation",
    "other",
]


class CaseLocation(BaseModel):
    state: str = ""
    city: str = ""


class CaseCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    category: str = Field(min_length=1, max_length=64)
    product_or_service: str = Field(min_length=1, max_length=255)
    model_or_identifier: str | None = Field(default=None, max_length=255)
    seller_name: str | None = Field(default=None, max_length=255)
    manufacturer_name: str | None = Field(default=None, max_length=255)
    purchase_date: date | None = None
    location: CaseLocation | None = None
    location_state: str | None = Field(default=None, max_length=120)
    location_city: str | None = Field(default=None, max_length=120)
    issue_summary: str = Field(min_length=10, max_length=4000)
    requested_outcome: RequestedOutcomeType = "repair_or_replacement"

    @field_validator("purchase_date", mode="before")
    @classmethod
    def empty_date_to_none(cls, value: object) -> object:
        if value == "":
            return None
        return value

    @model_validator(mode="after")
    def merge_location_fields(self) -> "CaseCreateRequest":
        if self.location is not None:
            self.location_state = self.location.state or self.location_state
            self.location_city = self.location.city or self.location_city
        return self


class CaseUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=64)
    product_or_service: str | None = Field(default=None, min_length=1, max_length=255)
    model_or_identifier: str | None = Field(default=None, max_length=255)
    seller_name: str | None = Field(default=None, max_length=255)
    manufacturer_name: str | None = Field(default=None, max_length=255)
    purchase_date: date | None = None
    location: CaseLocation | None = None
    location_state: str | None = Field(default=None, max_length=120)
    location_city: str | None = Field(default=None, max_length=120)
    issue_summary: str | None = Field(default=None, min_length=10, max_length=4000)
    requested_outcome: RequestedOutcomeType | None = None
    status: CaseStatusType | None = None

    @field_validator("purchase_date", mode="before")
    @classmethod
    def empty_date_to_none(cls, value: object) -> object:
        if value == "":
            return None
        return value

    @model_validator(mode="after")
    def merge_location_fields(self) -> "CaseUpdateRequest":
        if self.location is not None:
            self.location_state = self.location.state or self.location_state
            self.location_city = self.location.city or self.location_city
        return self


class CaseResponse(BaseModel):
    id: uuid.UUID
    title: str
    category: str
    product_or_service: str
    model_or_identifier: str | None
    seller_name: str | None
    manufacturer_name: str | None
    purchase_date: date | None
    location: CaseLocation | None
    issue_summary: str
    requested_outcome: str
    status: str
    created_at: datetime
    updated_at: datetime


class CaseDeleteResponse(BaseModel):
    job_id: str
