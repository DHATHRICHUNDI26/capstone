from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.security import create_access_token
from app.core.dependencies import get_rag_service
from app.main import app
from app.schemas.rag import (
    RAGQueryResponse,
    RAGSourceResponse,
)


def make_response():
    document_id = uuid4()

    return RAGQueryResponse(
        query_id=uuid4(),
        question="What is the leave policy?",
        answer="Employees receive 20 days of annual leave.",
        sources=[
            RAGSourceResponse(
                document_id=document_id,
                filename="leave_policy.pdf",
                page_number=2,
                relevance_score=0.91,
            )
        ],
        created_at=datetime.now(timezone.utc),
    )


@pytest.mark.parametrize(
    "role_name",
    ["Admin", "Employee", "Viewer"],
)
def test_authorized_roles_can_query(
    client,
    mock_db,
    test_user,
    monkeypatch,
    role_name,
):
    test_user.role.name = role_name
    mock_db.scalar.return_value = test_user

    expected_response = make_response()

    mock_rag_service = SimpleNamespace(
        query_documents=lambda **kwargs: expected_response
    )

    monkeypatch.setitem(
        app.dependency_overrides,
        get_rag_service,
        lambda: mock_rag_service,
    )

    token = create_access_token(str(test_user.id))

    response = client.post(
        "/api/v1/rag/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": "What is the leave policy?"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["query_id"] == str(expected_response.query_id)
    assert data["question"] == "What is the leave policy?"
    assert data["answer"] == (
        "Employees receive 20 days of annual leave."
    )

    assert len(data["sources"]) == 1
    assert data["sources"][0]["filename"] == "leave_policy.pdf"
    assert data["sources"][0]["page_number"] == 2
    assert data["sources"][0]["relevance_score"] == 0.91


def test_unauthorized_role_cannot_query(
    client,
    mock_db,
    test_user,
):
    test_user.role.name = "Guest"
    mock_db.scalar.return_value = test_user

    token = create_access_token(str(test_user.id))

    response = client.post(
        "/api/v1/rag/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": "What is the leave policy?"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to perform this action"
    )


def test_missing_token_returns_401(client):
    response = client.post(
        "/api/v1/rag/query",
        json={"question": "What is the leave policy?"},
    )

    assert response.status_code == 401


def test_empty_question_returns_422(
    client,
    mock_db,
    test_user,
):
    mock_db.scalar.return_value = test_user

    token = create_access_token(str(test_user.id))

    response = client.post(
        "/api/v1/rag/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": "   "},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Question cannot be empty."