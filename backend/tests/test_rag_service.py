
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services import rag_service


class FakeResult:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values


class FakeDB:
    def __init__(self, results):
        self.results = list(results)

    def scalars(self, statement):
        return FakeResult(self.results.pop(0))


def make_user(role_name, role_id):
    return SimpleNamespace(
        id=uuid4(),
        role_id=role_id,
        role=SimpleNamespace(name=role_name),
    )


def make_document(document_id, filename):
    return SimpleNamespace(
        id=document_id,
        original_filename=filename,
        processing_status="completed",
    )


def test_admin_can_access_all_completed_documents():
    document_ids = [uuid4(), uuid4()]
    db = FakeDB([document_ids])
    admin = make_user("Admin", 1)

    result = rag_service.get_accessible_document_ids(
        db=db,
        current_user=admin,
    )

    assert result == [str(document_id) for document_id in document_ids]


@pytest.mark.parametrize(
    "role_name",
    ["Employee", "Viewer"],
)
def test_employee_and_viewer_access_only_assigned_documents(role_name):
    document_ids = [uuid4()]
    db = FakeDB([document_ids])
    user = make_user(role_name, 2)

    result = rag_service.get_accessible_document_ids(
        db=db,
        current_user=user,
    )

    assert result == [str(document_ids[0])]


def test_unsupported_role_is_rejected():
    db = FakeDB([])
    user = make_user("Unknown", 99)

    with pytest.raises(ValueError, match="not permitted"):
        rag_service.get_accessible_document_ids(
            db=db,
            current_user=user,
        )


def test_rag_query_returns_authorized_sources(monkeypatch):
    document_id = uuid4()
    document = make_document(
        document_id,
        "leave_policy.pdf",
    )

    db = FakeDB([
        [document_id],
        [document],
    ])

    employee = make_user("Employee", 2)

    captured = {}

    def mock_query_chunks(**kwargs):
        captured["query_arguments"] = kwargs

        return {
            "ids": [["chunk-1"]],
            "documents": [["Employees receive 20 days of annual leave."]],
            "metadatas": [[
                {
                    "document_id": str(document_id),
                    "page_number": 2,
                }
            ]],
            "distances": [[0.09]],
        }

    def mock_generate_answer(question, context, user_id=None):
        captured["question"] = question
        captured["context"] = context
        return "Employees receive 20 days of annual leave."

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_query_embedding",
        lambda query, user_id=None: [0.1] * 768,
    )

    monkeypatch.setattr(
        rag_service.vector_store,
        "query_chunks",
        mock_query_chunks,
    )

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_answer",
        mock_generate_answer,
    )

    result = rag_service.query_documents(
        db=db,
        current_user=employee,
        question="How much annual leave is provided?",
    )

    assert result.question == "How much annual leave is provided?"
    assert result.answer == (
        "Employees receive 20 days of annual leave."
    )

    assert len(result.sources) == 1

    source = result.sources[0]

    assert source.document_id == document_id
    assert source.filename == "leave_policy.pdf"
    assert source.page_number == 2
    assert source.relevance_score == pytest.approx(0.91)

    assert captured["query_arguments"]["document_ids"] == [
        str(document_id)
    ]

    assert "20 days of annual leave" in captured["context"]


def test_unauthorized_chunks_never_reach_gemini(monkeypatch):
    authorized_id = uuid4()
    unauthorized_id = uuid4()

    authorized_document = make_document(
        authorized_id,
        "authorized.pdf",
    )

    db = FakeDB([
        [authorized_id],
        [authorized_document],
    ])

    employee = make_user("Employee", 2)

    captured = {}

    def mock_query_chunks(**kwargs):
        return {
            "ids": [["chunk-1", "chunk-2"]],
            "documents": [
                [
                    "Authorized document content.",
                    "SECRET UNAUTHORIZED CONTENT.",
                ]
            ],
            "metadatas": [[
                {
                    "document_id": str(authorized_id),
                    "page_number": 1,
                },
                {
                    "document_id": str(unauthorized_id),
                    "page_number": 5,
                },
            ]],
            "distances": [[0.1, 0.2]],
        }

    def mock_generate_answer(question, context, user_id=None):
        captured["context"] = context
        return "Answer from authorized content."

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_query_embedding",
        lambda query, user_id=None: [0.1] * 768,
    )

    monkeypatch.setattr(
        rag_service.vector_store,
        "query_chunks",
        mock_query_chunks,
    )

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_answer",
        mock_generate_answer,
    )

    result = rag_service.query_documents(
        db=db,
        current_user=employee,
        question="What does the document say?",
    )

    assert len(result.sources) == 1
    assert result.sources[0].document_id == authorized_id

    assert "Authorized document content." in captured["context"]
    assert "SECRET UNAUTHORIZED CONTENT." not in captured["context"]


def test_no_accessible_documents_skips_embedding_and_gemini(monkeypatch):
    db = FakeDB([[]])
    employee = make_user("Employee", 2)

    embedding_called = False
    answer_called = False

    def mock_embedding(query, user_id=None):
        nonlocal embedding_called
        embedding_called = True
        return [0.1] * 768

    def mock_answer(question, context, user_id=None):
        nonlocal answer_called
        answer_called = True
        return "Unexpected answer."

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_query_embedding",
        mock_embedding,
    )

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_answer",
        mock_answer,
    )

    result = rag_service.query_documents(
        db=db,
        current_user=employee,
        question="What is the leave policy?",
    )

    assert result.sources == []
    assert result.answer == rag_service.NO_INFORMATION_ANSWER
    assert embedding_called is False
    assert answer_called is False


def test_empty_vector_results_skip_gemini(monkeypatch):
    document_id = uuid4()
    db = FakeDB([[document_id]])
    admin = make_user("Admin", 1)

    answer_called = False

    def mock_answer(question, context, user_id=None):
        nonlocal answer_called
        answer_called = True
        return "Unexpected answer."

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_query_embedding",
        lambda query, user_id=None: [0.1] * 768,
    )

    monkeypatch.setattr(
        rag_service.vector_store,
        "query_chunks",
        lambda **kwargs: {
            "ids": [[]],
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]],
        },
    )

    monkeypatch.setattr(
        rag_service.ai_service,
        "generate_answer",
        mock_answer,
    )

    result = rag_service.query_documents(
        db=db,
        current_user=admin,
        question="What is the leave policy?",
    )

    assert result.sources == []
    assert result.answer == rag_service.NO_INFORMATION_ANSWER
    assert answer_called is False


def test_empty_question_is_rejected():
    db = FakeDB([])
    admin = make_user("Admin", 1)

    with pytest.raises(ValueError, match="Question cannot be empty"):
        rag_service.query_documents(
            db=db,
            current_user=admin,
            question=" ",
        )
