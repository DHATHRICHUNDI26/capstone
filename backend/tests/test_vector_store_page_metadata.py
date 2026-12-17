import pytest

from app.core.config import settings
from app.services.vector_store import VectorStore


class FakeCollection:
    def __init__(self):
        self.upsert_arguments = None

    def upsert(self, **kwargs):
        self.upsert_arguments = kwargs


@pytest.fixture
def vector_store():
    store = VectorStore.__new__(VectorStore)
    store.collection = FakeCollection()
    return store


def create_embedding():
    return [0.1] * settings.gemini_embedding_dimensions


def test_pdf_page_numbers_are_stored_in_metadata(vector_store):
    vector_store.upsert_document_chunks(
        document_id="document-1",
        attempt_number=1,
        chunks=["First page text", "Second page text"],
        embeddings=[create_embedding(), create_embedding()],
        page_numbers=[1, 2],
    )

    metadata = vector_store.collection.upsert_arguments["metadatas"]

    assert metadata[0]["page_number"] == 1
    assert metadata[1]["page_number"] == 2


def test_txt_chunks_omit_page_number_metadata(vector_store):
    vector_store.upsert_document_chunks(
        document_id="document-2",
        attempt_number=1,
        chunks=["First text chunk", "Second text chunk"],
        embeddings=[create_embedding(), create_embedding()],
        page_numbers=[None, None],
    )

    metadata = vector_store.collection.upsert_arguments["metadatas"]

    assert "page_number" not in metadata[0]
    assert "page_number" not in metadata[1]


def test_page_number_count_must_match_chunk_count(vector_store):
    with pytest.raises(
        ValueError,
        match="Number of chunks and page numbers must match",
    ):
        vector_store.upsert_document_chunks(
            document_id="document-3",
            attempt_number=1,
            chunks=["First chunk", "Second chunk"],
            embeddings=[create_embedding(), create_embedding()],
            page_numbers=[1],
        )