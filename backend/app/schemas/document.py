
from datetime import datetime
from uuid import UUID


from pydantic import BaseModel, ConfigDict, Field

class DocumentUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    original_filename: str
    file_type: str
    file_size: int
    uploaded_by: UUID
    processing_status: str
    created_at: datetime


class DocumentProcessingAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    attempt_number: int
    status: str
    started_at: datetime
    completed_at: datetime | None
    error_message: str | None


class DocumentProcessingStatusResponse(BaseModel):
    document_id: UUID
    processing_status: str
    error_message: str | None
    latest_attempt: DocumentProcessingAttemptResponse | None
class DocumentListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    original_filename: str
    file_type: str
    file_size: int
    uploaded_by: UUID
    processing_status: str
    created_at: datetime


class DocumentListResponse(BaseModel):
    items: list[DocumentListItem]
    total: int
    page: int
    page_size: int
    total_pages: int
class DocumentDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    original_filename: str
    file_type: str
    file_size: int
    uploaded_by: UUID
    processing_status: str
    error_message: str | None
    created_at: datetime
    updated_at: datetime



class DocumentPermissionUpdateRequest(BaseModel):
    role_ids: list[int]


class DocumentPermissionUpdateResponse(BaseModel):
    document_id: UUID
    role_ids: list[int]
class DocumentPermissionResponse(BaseModel):
    document_id: UUID
    role_ids: list[int]