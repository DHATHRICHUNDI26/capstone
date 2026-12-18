from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_rag_service,
    require_roles,
)
from app.models.user import User
from app.schemas.rag import (
    RAGQueryRequest,
    RAGQueryResponse,
)
from app.services.rag_service import RAGService


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


@router.post(
    "/query",
    response_model=RAGQueryResponse,
)
def ask_question(
    request: RAGQueryRequest,
    current_user: User = Depends(
        require_roles("Admin", "Employee", "Viewer")
    ),
    db: Session = Depends(get_db),
    rag_service: RAGService = Depends(get_rag_service),
):
    try:
        return rag_service.query_documents(
            db=db,
            current_user=current_user,
            question=request.question,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc