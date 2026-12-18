import pytest

from app.core.config import settings
from app.services.vector_store import VectorStore


@pytest.fixture
def vector_store(tmp_path, monkeypatch):
    test_directory = tmp_path / "chroma_test"
    monkeypatch.setattr(
        settings,
        "chroma_persist_directory",
        str(test_directory),
    )
    return VectorStore()
@pytest.fixture
def sample_embeddings():
    dimensions = settings.gemini_embedding_dimensions
    return [
        [0.1] * dimensions,
        [0.2] * dimensions,
    ]
@pytest.fixture
def sample_chunks():
    return [
        "Employee leave policy allows 12 casual leaves annually.",
        "Employees receive 8 sick leaves annually.",
    ]
def test_insert_and_retrieve_document_chunks(
    vector_store,
    sample_chunks,
    sample_embeddings,
):
    document_id = "document-001"
    vector_store.upsert_document_chunks(
        document_id,
        1,
        sample_chunks,
        sample_embeddings,
    )
    stored = vector_store.get_document_vectors(document_id)
    assert vector_store.count() == 2
    assert len(stored["ids"]) == 2
    assert set(stored["documents"]) == set(sample_chunks)
    for metadata in stored["metadatas"]:
        assert metadata["document_id"] == document_id
        assert metadata["attempt_number"] == 1
def test_query_document_chunks(
    vector_store,
    sample_chunks,
    sample_embeddings,
):
    vector_store.upsert_document_chunks(
        "document-002",
        1,
        sample_chunks,
        sample_embeddings,
    )
    results = vector_store.query_chunks(
        query_embedding=sample_embeddings[0],
        n_results=2,
    )
    assert len(results["ids"][0]) == 2
    assert len(results["documents"][0]) == 2
    assert len(results["distances"][0]) == 2
def test_processing_attempts_are_isolated(
    vector_store,
    sample_embeddings,
):
    document_id = "document-003"
    vector_store.upsert_document_chunks(
        document_id,
        1,
        ["First processing attempt."],
        [sample_embeddings[0]],
    )
    vector_store.upsert_document_chunks(
        document_id,
        2,
        ["Second processing attempt."],
        [sample_embeddings[1]],
    )
    assert vector_store.count() == 2
    vector_store.delete_document_attempt(document_id, 1)
    stored = vector_store.get_document_vectors(document_id)
    assert len(stored["ids"]) == 1
    assert stored["metadatas"][0]["attempt_number"] == 2
    assert vector_store.count() == 1
def test_delete_previous_attempts(
    vector_store,
    sample_embeddings,
):
    document_id = "document-004"
    for attempt in [1, 2, 3]:
        vector_store.upsert_document_chunks(
            document_id,
            attempt,
            [f"Attempt {attempt} content."],
            [sample_embeddings[0]],
        )
    vector_store.delete_previous_attempts(
        document_id,
        successful_attempt_number=3,
    )
    stored = vector_store.get_document_vectors(document_id)
    assert len(stored["ids"]) == 1
    assert stored["metadatas"][0]["attempt_number"] == 3
def test_reject_mismatched_chunks_and_embeddings(vector_store):
    with pytest.raises(ValueError, match="must match"):
        vector_store.upsert_document_chunks(
            "document-005",
            1,
            ["Chunk one", "Chunk two"],
            [[0.1] * settings.gemini_embedding_dimensions],
        )
    assert vector_store.count() == 0
def test_reject_invalid_embedding_dimensions(vector_store):
    with pytest.raises(ValueError, match="dimensions"):
        vector_store.upsert_document_chunks(
            "document-006",
            1,
            ["Test chunk"],
            [[0.1, 0.2, 0.3]],
        )
    assert vector_store.count() == 0
def test_reject_invalid_attempt_number(vector_store):
    with pytest.raises(ValueError, match="greater than zero"):
        vector_store.upsert_document_chunks(
            "document-007",
            0,
            ["Test chunk"],
            [[0.1] * settings.gemini_embedding_dimensions],
        )
    assert vector_store.count() == 0
def test_reject_empty_query_embedding(vector_store):
    with pytest.raises(ValueError, match="cannot be empty"):
        vector_store.query_chunks([])
def test_empty_document_filter_returns_no_results(vector_store):
    results = vector_store.query_chunks(
        query_embedding=[0.1] * settings.gemini_embedding_dimensions,
        document_ids=[],
    )
    assert results["ids"] == [[]]
    assert results["documents"] == [[]]
