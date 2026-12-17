import pytest

from app.services import document_indexing


def test_document_indexing_pipeline(monkeypatch):
    pages = [
        (1, "Page one content."),
        (2, "Page two content."),
    ]

    page_chunks = [
        (1, "First chunk."),
        (2, "Second chunk."),
    ]

    embeddings = [
        [0.1] * 768,
        [0.2] * 768,
    ]

    embedding_calls = []
    stored_data = {}

    def mock_embedding(text, title=None, user_id=None):
        embedding_calls.append((text, title))
        return embeddings[len(embedding_calls) - 1]

    def mock_upsert(**kwargs):
        stored_data.update(kwargs)

    monkeypatch.setattr(
        document_indexing,
        "extract_document_pages",
        lambda **kwargs: pages,
    )

    monkeypatch.setattr(
        document_indexing,
        "chunk_document_pages",
        lambda extracted_pages: page_chunks,
    )

    monkeypatch.setattr(
        document_indexing.ai_service,
        "generate_document_embedding",
        mock_embedding,
    )

    monkeypatch.setattr(
        document_indexing.vector_store,
        "upsert_document_chunks",
        mock_upsert,
    )

    result = document_indexing.index_document(
        document_id="document-001",
        attempt_number=1,
        file_path="test.pdf",
        file_type=".pdf",
        title="Test Document",
    )

    assert result == {
        "document_id": "document-001",
        "attempt_number": 1,
        "chunk_count": 2,
        "embedding_count": 2,
        "status": "indexed",
    }

    assert embedding_calls == [
        ("First chunk.", "Test Document"),
        ("Second chunk.", "Test Document"),
    ]

    assert stored_data["document_id"] == "document-001"
    assert stored_data["attempt_number"] == 1
    assert stored_data["chunks"] == [
        "First chunk.",
        "Second chunk.",
    ]
    assert stored_data["embeddings"] == embeddings
    assert stored_data["page_numbers"] == [1, 2]


def test_indexing_stops_when_embedding_fails(monkeypatch):
    pages = [(1, "Document content.")]

    page_chunks = [(1, "First chunk.")]

    upsert_called = False

    def mock_embedding(text, title=None, user_id=None):
        raise RuntimeError("Mock embedding failure")

    def mock_upsert(**kwargs):
        nonlocal upsert_called
        upsert_called = True

    monkeypatch.setattr(
        document_indexing,
        "extract_document_pages",
        lambda **kwargs: pages,
    )

    monkeypatch.setattr(
        document_indexing,
        "chunk_document_pages",
        lambda extracted_pages: page_chunks,
    )

    monkeypatch.setattr(
        document_indexing.ai_service,
        "generate_document_embedding",
        mock_embedding,
    )

    monkeypatch.setattr(
        document_indexing.vector_store,
        "upsert_document_chunks",
        mock_upsert,
    )

    with pytest.raises(RuntimeError, match="Mock embedding failure"):
        document_indexing.index_document(
            document_id="document-002",
            attempt_number=1,
            file_path="test.txt",
            file_type=".txt",
        )

    assert upsert_called is False


def test_indexing_rejects_empty_document_id():
    with pytest.raises(ValueError, match="Document ID"):
        document_indexing.index_document(
            document_id="",
            attempt_number=1,
            file_path="test.txt",
            file_type=".txt",
        )


def test_indexing_rejects_invalid_attempt_number():
    with pytest.raises(ValueError, match="greater than zero"):
        document_indexing.index_document(
            document_id="document-003",
            attempt_number=0,
            file_path="test.txt",
            file_type=".txt",
        )
