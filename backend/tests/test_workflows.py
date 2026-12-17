from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.core.dependencies import get_current_user
from app.main import app
from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.support_request import SupportRequest


@pytest.fixture
def authenticated_employee(test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user
    yield test_user
    app.dependency_overrides.pop(get_current_user, None)


def test_employee_can_submit_support_request_proposal(
    client,
    mock_db,
    authenticated_employee,
):
    approval_id = uuid4()

    def assign_approval_id():
        for add_call in mock_db.add.call_args_list:
            obj = add_call.args[0]
            if isinstance(obj, Approval):
                obj.id = approval_id

    mock_db.flush.side_effect = assign_approval_id

    response = client.post(
        "/api/v1/workflows/support-requests",
        json={
            "title": "Laptop not working",
            "description": "My laptop does not start.",
            "category": "Technical",
            "priority": "High",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["approval_id"] == str(approval_id)
    assert data["status"] == "pending"
    assert data["proposed_by"] == str(authenticated_employee.id)
    assert data["created_at"] is not None

    added_objects = [
        item.args[0]
        for item in mock_db.add.call_args_list
    ]

    approval = next(
        obj for obj in added_objects
        if isinstance(obj, Approval)
    )

    audit_log = next(
        obj for obj in added_objects
        if isinstance(obj, AuditLog)
    )

    assert approval.proposed_by == authenticated_employee.id
    assert approval.status == "pending"
    assert approval.request_payload == {
        "title": "Laptop not working",
        "description": "My laptop does not start.",
        "category": "Technical",
        "priority": "High",
    }

    assert audit_log.user_id == authenticated_employee.id
    assert audit_log.action == "support_request.proposed"
    assert audit_log.entity_type == "approval"
    assert audit_log.entity_id == approval_id
    assert audit_log.details == {"status": "pending"}

    # Proposal creation must not create a SupportRequest.
    assert not any(
        isinstance(obj, SupportRequest)
        for obj in added_objects
    )

    # Approval is flushed before the audit entry is committed.
    mock_db.flush.assert_called_once()

    # Approval and AuditLog are committed in one transaction.
    mock_db.commit.assert_called_once()
    mock_db.rollback.assert_not_called()


def test_non_employee_cannot_submit_support_request_proposal(
    client,
    mock_db,
):
    viewer = SimpleNamespace(
        id=uuid4(),
        is_active=True,
        role=SimpleNamespace(name="Viewer"),
    )

    app.dependency_overrides[get_current_user] = lambda: viewer

    try:
        response = client.post(
            "/api/v1/workflows/support-requests",
            json={
                "title": "Laptop not working",
                "description": "My laptop does not start.",
                "category": "Technical",
                "priority": "High",
            },
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 403
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()


def test_proposal_creation_rolls_back_on_database_error(
    client,
    mock_db,
    authenticated_employee,
):
    mock_db.commit.side_effect = SQLAlchemyError(
        "Database failure"
    )

    with pytest.raises(SQLAlchemyError):
        client.post(
            "/api/v1/workflows/support-requests",
            json={
                "title": "Laptop not working",
                "description": "My laptop does not start.",
                "category": "Technical",
                "priority": "High",
            },
        )

    mock_db.rollback.assert_called_once()


@pytest.mark.parametrize(
    "payload",
    [
        {
            "title": "",
            "description": "My laptop does not start.",
            "category": "Technical",
            "priority": "High",
        },
        {
            "title": "Laptop not working",
            "description": "",
            "category": "Technical",
            "priority": "High",
        },
    ],
)
def test_invalid_proposal_payload_returns_422(
    client,
    mock_db,
    authenticated_employee,
    payload,
):
    response = client.post(
        "/api/v1/workflows/support-requests",
        json=payload,
    )

    assert response.status_code == 422
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()