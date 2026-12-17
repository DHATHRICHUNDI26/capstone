from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class RAGQueryRequest(BaseModel):
    question: str


class RAGSourceResponse(BaseModel):
    document_id: UUID
    filename: str
    page_number: int | None
    relevance_score: float


class RAGQueryResponse(BaseModel):
    query_id: UUID
    question: str
    answer: str
    sources: list[RAGSourceResponse]
    created_at: datetime