from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_role_permissions import DocumentRolePermission
from app.models.user import User
from app.schemas.rag import (
    RAGQueryResponse,
    RAGSourceResponse,
)
from app.services.vector_store import vector_store
from app.shared.ai_service import ai_service
from app.core.observability import observe, update_observation


NO_INFORMATION_ANSWER = (
    "The information is not available in the documents "
    "you have access to."
)


def get_accessible_document_ids(
    db: Session,
    current_user: User,
) -> list[str]:
    """Return completed document IDs accessible to the user."""

    role_name = current_user.role.name

    if role_name == "Admin":
        statement = select(Document.id).where(
            Document.processing_status == "completed"
        )

    elif role_name in ("Employee", "Viewer"):
        statement = (
            select(Document.id)
            .join(
                DocumentRolePermission,
                DocumentRolePermission.document_id == Document.id,
            )
            .where(
                DocumentRolePermission.role_id == current_user.role_id,
                Document.processing_status == "completed",
            )
        )

    else:
        raise ValueError("User role is not permitted to query documents.")

    document_ids = db.scalars(statement).all()

    return [str(document_id) for document_id in document_ids]


def _query_documents(
    db: Session,
    current_user: User,
    question: str,
    ai_service_instance=None,
    vector_store_instance=None,
) -> RAGQueryResponse:
    """Retrieve authorized document context and generate an answer."""

    # Use injected dependencies, falling back to existing shared instances.
    ai = ai_service_instance or ai_service
    store = vector_store_instance or vector_store

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    query_id = uuid4()
    created_at = datetime.now(timezone.utc)

    # Step 1: Determine which completed documents the user can access.
    accessible_document_ids = get_accessible_document_ids(
        db=db,
        current_user=current_user,
    )

    # No accessible documents: do not query ChromaDB or Gemini.
    if not accessible_document_ids:
        return RAGQueryResponse(
            query_id=query_id,
            question=question,
            answer=NO_INFORMATION_ANSWER,
            sources=[],
            created_at=created_at,
        )

    # Step 2: Generate the query embedding.
    query_embedding = ai.generate_query_embedding(
        query=question,
        user_id=current_user.id,
    )

    # Step 3: Search only authorized documents.
    with observe(
        name="chromadb-document-retrieval",
        as_type="retriever",
        model="chromadb",
        metadata={"top_k": 5},
    ) as retrieval_observation:
        search_results = store.query_chunks(
            query_embedding=query_embedding,
            n_results=5,
            document_ids=accessible_document_ids,
        )

        retrieved_ids = search_results.get("ids", [[]])[0]

        update_observation(
            retrieval_observation,
            output={"retrieved_chunk_count": len(retrieved_ids)},
        )

    result_documents = search_results.get("documents", [[]])[0]
    result_metadatas = search_results.get("metadatas", [[]])[0]
    result_distances = search_results.get("distances", [[]])[0]

    # Step 4: Fetch database metadata for authorized documents.
    authorized_ids = set(accessible_document_ids)

    retrieved_document_ids = {
        metadata.get("document_id")
        for metadata in result_metadatas
        if metadata
        and metadata.get("document_id") in authorized_ids
    }

    if not retrieved_document_ids:
        return RAGQueryResponse(
            query_id=query_id,
            question=question,
            answer=NO_INFORMATION_ANSWER,
            sources=[],
            created_at=created_at,
        )

    documents = db.scalars(
        select(Document).where(
            Document.id.in_(retrieved_document_ids),
            Document.processing_status == "completed",
        )
    ).all()

    document_map = {
        str(document.id): document
        for document in documents
    }

    # Step 5: Build context and source references.
    context_parts = []
    sources = []

    for index, chunk in enumerate(result_documents):
        if not chunk or not chunk.strip():
            continue

        metadata = result_metadatas[index]

        if not metadata:
            continue

        document_id = metadata.get("document_id")

        # Defense in depth: never include unauthorized chunks.
        if document_id not in authorized_ids:
            continue

        document = document_map.get(document_id)

        if document is None:
            continue

        distance = result_distances[index]

        if distance is None:
            continue

        relevance_score = max(
            0.0,
            min(1.0, 1.0 - float(distance)),
        )

        page_number = metadata.get("page_number")

        context_parts.append(
            f"Source: {document.original_filename}\n"
            f"Page: {page_number if page_number is not None else 'N/A'}\n"
            f"Content:\n{chunk}"
        )

        sources.append(
            RAGSourceResponse(
                document_id=document.id,
                filename=document.original_filename,
                page_number=page_number,
                relevance_score=relevance_score,
            )
        )

    # No usable authorized chunks: do not call Gemini.
    if not context_parts:
        return RAGQueryResponse(
            query_id=query_id,
            question=question,
            answer=NO_INFORMATION_ANSWER,
            sources=[],
            created_at=created_at,
        )

    # Step 6: Generate an answer using authorized context only.
    context = "\n\n".join(context_parts)

    answer = ai.generate_answer(
        question=question,
        context=context,
        user_id=current_user.id,
    )

    # Step 7: Return answer and source references.
    return RAGQueryResponse(
        query_id=query_id,
        question=question,
        answer=answer,
        sources=sources,
        created_at=created_at,
    )


def query_documents(
    db: Session,
    current_user: User,
    question: str,
    ai_service_instance=None,
    vector_store_instance=None,
) -> RAGQueryResponse:
    """Run the complete RAG pipeline under one Langfuse trace."""

    with observe(
        name="rag-query",
        as_type="chain",
        model="rag-pipeline",
        metadata={
            "operation": "authorized_document_question_answering",
            "user_role": current_user.role.name,
        },
    ):
        return _query_documents(
            db=db,
            current_user=current_user,
            question=question,
            ai_service_instance=ai_service_instance,
            vector_store_instance=vector_store_instance,
        )


class RAGService:
    """RAG service with injectable AI and vector-store dependencies."""

    def __init__(self, ai_service, vector_store):
        self.ai_service = ai_service
        self.vector_store = vector_store

    def query_documents(
        self,
        db: Session,
        current_user: User,
        question: str,
    ) -> RAGQueryResponse:
        return query_documents(
            db=db,
            current_user=current_user,
            question=question,
            ai_service_instance=self.ai_service,
            vector_store_instance=self.vector_store,
        )