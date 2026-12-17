from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class ApprovalListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    proposed_by: UUID
    request_payload: dict[str, Any]
    status: str
    created_at: datetime
    support_request_id: UUID | None

class ApprovalListResponse(BaseModel):
    items: list[ApprovalListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class ApprovalDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    proposed_by: UUID
    request_payload: dict[str, Any]
    status: str
    reviewed_by: UUID | None
    decision_at: datetime | None
    rejection_reason: str | None
    support_request_id: UUID | None
    created_at: datetime


class ApprovalRejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Rejection reason cannot be empty.")

        return value