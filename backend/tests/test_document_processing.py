from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
import pytest
from app.services import document_processing
class FakeQuery:
    def __init__(self, model):
        self.model = model
    def where(self, *args):
        return self
    def with_for_update(self):
        return self
class FakeSession:
    def __init__(self, document, scalar_results):
        self.document = document
        self.scalar_results = list(scalar_results)
        self.added = []
        self.commits = 0
        self.rollbacks = 0
        self.closed = False
    def __enter__(self):
        return self
    def __exit__(self, *args):
        self.closed = True
    def scalar(self, query):
        return self.scalar_results.pop(0)
    def add(self, obj):
        self.added.append(obj)
    def commit(self):
        self.commits += 1
    def rollback(self):
        self.rollbacks += 1
    def get(self, model, document_id):
        return self.document
@pytest.fixture
def document():
    return SimpleNamespace(
        id=uuid4(),
        uploaded_by=uuid4(),
        file_path="uploads/test.txt",
        file_type="txt",
        title="Test Document",
        processing_status="pending",
        error_message=None,
        updated_at=datetime.now(timezone.utc),
)
def setup_processing(monkeypatch, document, scalar_results):
    session = FakeSession(document, scalar_results)
    monkeypatch.setattr(
        document_processing,
        "SessionLocal",
        lambda: session,
    )
    monkeypatch.setattr(
        document_processing,
        "select",
        lambda model: FakeQuery(model),
    )
    return session
def test_successful_document_processing(monkeypatch, document):
    session = setup_processing(
        monkeypatch,
        document,
        [document, None],
    )
    indexed = {}
    deleted = {}
    def mock_index(**kwargs):
        indexed.update(kwargs)
    def mock_delete_previous(**kwargs):
        deleted.update(kwargs)
    monkeypatch.setattr(
        document_processing,
        "index_document",
        mock_index,
    )
    monkeypatch.setattr(
        document_processing.vector_store,
        "delete_previous_attempts",
        mock_delete_previous,
    )
    monkeypatch.setattr(
        document_processing.vector_store,
        "delete_document_attempt",
        lambda **kwargs: pytest.fail(
            "Failed-attempt cleanup should not run"
        ),
    )
    document_processing.process_document(str(document.id))
    assert document.processing_status == "completed"
    assert document.error_message is None
    assert indexed["attempt_number"] == 1
    assert indexed["file_type"] == ".txt"
    assert deleted == {
        "document_id": str(document.id),
        "successful_attempt_number": 1,
    }
    assert session.commits == 2
    assert session.closed is True
    log = session.added[0]
    assert log.status == "completed"
    assert log.attempt_number == 1
    assert log.completed_at is not None
def test_failed_document_processing(monkeypatch, document):
    processing_log = SimpleNamespace(
        status="processing",
        error_message=None,
        completed_at=None,
        attempt_number=1,
    )
    session = setup_processing(
        monkeypatch,
        document,
        [document, None, processing_log],
    )
    deleted = {}
    def mock_index(**kwargs):
        raise RuntimeError("Embedding generation failed")
    def mock_delete(**kwargs):
        deleted.update(kwargs)
    monkeypatch.setattr(
        document_processing,
        "index_document",
        mock_index,
    )
    monkeypatch.setattr(
        document_processing.vector_store,
        "delete_document_attempt",
        mock_delete,
    )
    monkeypatch.setattr(
        document_processing.vector_store,
        "delete_previous_attempts",
        lambda **kwargs: pytest.fail(
            "Previous vectors must not be deleted"
        ),
    )
    document_processing.process_document(str(document.id))
    assert document.processing_status == "failed"
    assert document.error_message == "Embedding generation failed"
    assert processing_log.status == "failed"
    assert processing_log.error_message == "Embedding generation failed"
    assert processing_log.completed_at is not None
    assert deleted == {
        "document_id": str(document.id),
        "attempt_number": 1,
    }
    assert session.rollbacks == 1
    assert session.closed is True
def test_attempt_number_increments(monkeypatch, document):
    session = setup_processing(
        monkeypatch,
        document,
        [document, 3],
    )
    indexed = {}
    monkeypatch.setattr(
        document_processing,
        "index_document",
        lambda **kwargs: indexed.update(kwargs),
    )
    monkeypatch.setattr(
        document_processing.vector_store,
        "delete_previous_attempts",
        lambda **kwargs: None,
    )
    document_processing.process_document(str(document.id))
    assert indexed["attempt_number"] == 4
    assert session.added[0].attempt_number == 4
def test_missing_document_exits_safely(monkeypatch):
    session = setup_processing(
        monkeypatch,
        None,
        [None],
    )
    monkeypatch.setattr(
        document_processing,
        "index_document",
        lambda **kwargs: pytest.fail(
            "Indexing should not run"
        ),
    )
    document_processing.process_document(str(uuid4()))
    assert session.added == []
    assert session.commits == 0
    assert session.closed is True
def test_already_processing_document_is_skipped(monkeypatch, document):
    document.processing_status = "processing"
    session = setup_processing(
        monkeypatch,
        document,
        [document],
    )
    monkeypatch.setattr(
        document_processing,
        "index_document",
        lambda **kwargs: pytest.fail(
            "Already-processing document must be skipped"
        ),
    )
    document_processing.process_document(str(document.id))
    assert session.added == []
    assert session.commits == 0
    assert session.closed is True
