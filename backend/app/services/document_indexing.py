from typing import Any
from uuid import UUID

from app.services.document_chunking import chunk_document_pages
from app.services.document_extraction import extract_document_pages
from app.services.vector_store import vector_store
from app.shared.ai_service import ai_service


def index_document(
    document_id: str,
    attempt_number: int,
    file_path: str,
    file_type: str,
    title: str | None = None,
    user_id: UUID | None = None,
) -> dict[str, Any]:
    """
    Extract, chunk, embed, and index a document.
    Page numbers are preserved for source references.
    Processing status and attempt-log management are handled
    by the document processing workflow.
    """
    if not document_id:
        raise ValueError("Document ID cannot be empty.")
    if attempt_number <= 0:
        raise ValueError("Attempt number must be greater than zero.")
    # Step 1: Extract text while preserving page numbers.
    pages = extract_document_pages(
        file_path=file_path,
        file_type=file_type,
    )
    # Step 2: Chunk each page independently.
    page_chunks = chunk_document_pages(pages)
    if not page_chunks:
        raise ValueError("No document chunks were generated.")
    chunks = [chunk_text for _, chunk_text in page_chunks]
    page_numbers = [page_number for page_number, _ in page_chunks]
    # Step 3: Generate embeddings through the centralized AI service.
    embeddings = [
        ai_service.generate_document_embedding(
            text=chunk,
            title=title,
            user_id=user_id,
        )
        for chunk in chunks
    ]
    # Step 4: Store chunks, embeddings, and page metadata in ChromaDB.
    vector_store.upsert_document_chunks(
        document_id=document_id,
        attempt_number=attempt_number,
        chunks=chunks,
        embeddings=embeddings,
        page_numbers=page_numbers,
    )
    return {
        "document_id": document_id,
        "attempt_number": attempt_number,
        "chunk_count": len(chunks),
        "embedding_count": len(embeddings),
        "status": "indexed",
    }
