from pathlib import Path
from typing import Any

import chromadb

from app.core.config import settings


class VectorStore:
    """Manage persistent document vectors in ChromaDB."""

    def __init__(self) -> None:
        configured_path = Path(settings.chroma_persist_directory)

        if configured_path.is_absolute():
            self.persist_directory = configured_path
        else:
            backend_root = Path(__file__).resolve().parents[2]
            self.persist_directory = backend_root / configured_path

        self.persist_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory)
        )

        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )

    def upsert_document_chunks(
        self,
        document_id: str,
        attempt_number: int,
        chunks: list[str],
        embeddings: list[list[float]],
        page_numbers: list[int | None] | None = None,
    ) -> None:
        """Insert or update chunks with their source page metadata."""

        if not document_id:
            raise ValueError("Document ID cannot be empty.")

        if attempt_number <= 0:
            raise ValueError("Attempt number must be greater than zero.")

        if not chunks:
            raise ValueError("At least one document chunk is required.")

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of chunks and embeddings must match."
            )

        if page_numbers is not None and len(chunks) != len(page_numbers):
            raise ValueError(
                "Number of chunks and page numbers must match."
            )

        if any(not chunk.strip() for chunk in chunks):
            raise ValueError("Document chunks cannot be empty.")

        expected_dimensions = settings.gemini_embedding_dimensions

        for embedding in embeddings:
            if len(embedding) != expected_dimensions:
                raise ValueError(
                    f"Embedding must contain {expected_dimensions} dimensions."
                )

        ids = [
            f"{document_id}:{attempt_number}:{index}"
            for index in range(len(chunks))
        ]

        metadatas = []

        for index in range(len(chunks)):
            metadata = {
                "document_id": document_id,
                "attempt_number": attempt_number,
                "chunk_index": index,
            }

            if page_numbers is not None and page_numbers[index] is not None:
                metadata["page_number"] = page_numbers[index]

            metadatas.append(metadata)

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )

    def query_chunks(
        self,
        query_embedding: list[float],
        n_results: int = 5,
        document_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Retrieve similar document chunks."""

        if not query_embedding:
            raise ValueError("Query embedding cannot be empty.")

        if len(query_embedding) != settings.gemini_embedding_dimensions:
            raise ValueError(
                f"Query embedding must contain "
                f"{settings.gemini_embedding_dimensions} dimensions."
            )

        if n_results <= 0:
            raise ValueError("Number of results must be greater than zero.")

        if document_ids is not None and not document_ids:
            return {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }

        query_arguments: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
            "include": [
                "documents",
                "metadatas",
                "distances",
            ],
        }

        if document_ids is not None:
            query_arguments["where"] = {
                "document_id": {"$in": document_ids}
            }

        return self.collection.query(**query_arguments)

    def delete_document_attempt(
        self,
        document_id: str,
        attempt_number: int,
    ) -> None:
        """Delete vectors belonging to one processing attempt."""

        self.collection.delete(
            where={
                "$and": [
                    {"document_id": document_id},
                    {"attempt_number": attempt_number},
                ]
            }
        )

    def delete_previous_attempts(
        self,
        document_id: str,
        successful_attempt_number: int,
    ) -> None:
        """Remove older vectors after a new attempt succeeds."""

        self.collection.delete(
            where={
                "$and": [
                    {"document_id": document_id},
                    {
                        "attempt_number": {
                            "$ne": successful_attempt_number
                        }
                    },
                ]
            }
        )

    def get_document_vectors(
        self,
        document_id: str,
    ) -> dict[str, Any]:
        """Retrieve stored vectors and metadata for a document."""

        return self.collection.get(
            where={"document_id": document_id},
            include=[
                "documents",
                "metadatas",
            ],
        )

    def count(self) -> int:
        """Return the total number of stored chunks."""

        return self.collection.count()


vector_store = VectorStore()