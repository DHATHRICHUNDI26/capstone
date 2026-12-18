from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SupportRequestProposalCreate(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category: str = Field(min_length=1)
    priority: str = Field(min_length=1)
class SupportRequestProposalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    approval_id: UUID
    status: Literal["pending"]
    proposed_by: UUID
    created_at: datetime
class WorkflowAgentRequest(BaseModel):
    message: str = Field(min_length=1)


class WorkflowAgentResponse(BaseModel):
    answer: str