from datetime import datetime, timezone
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


@pytest.fixture
def authenticated_admin(admin_user):
    app.dependency_overrides[get_current_user] = lambda: admin_user
    yield admin_user
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def pending_approval(test_user):
    return Approval(
        id=uuid4(),
        proposed_by=test_user.id,
        request_payload={
            "title": "Laptop not working",
            "description": "Laptop does not start.",
            "category": "Technical",
            "priority": "High",
        },
        status="pending",
        created_at=datetime.now(timezone.utc),
    )


def configure_approval_query(mock_db, approval):
    mock_db.scalars.return_value.first.return_value = approval


def test_employee_can_view_own_approval(
    client,
    mock_db,
    authenticated_employee,
    pending_approval,
):
    mock_db.get.return_value = pending_approval

    response = client.get(
        f"/api/v1/approvals/{pending_approval.id}"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "pending"


def test_employee_cannot_view_another_employees_approval(
    client,
    mock_db,
    authenticated_employee,
    pending_approval,
):
    pending_approval.proposed_by = uuid4()
    mock_db.get.return_value = pending_approval

    response = client.get(
        f"/api/v1/approvals/{pending_approval.id}"
    )

    assert response.status_code == 403


def test_admin_can_approve_employee_proposal(
    client,
    mock_db,
    authenticated_admin,
    pending_approval,
):
    configure_approval_query(mock_db, pending_approval)

    support_request_id = uuid4()

    def assign_support_request_id():
        for call in mock_db.add.call_args_list:
            obj = call.args[0]

            if isinstance(obj, SupportRequest):
                obj.id = support_request_id

    mock_db.flush.side_effect = assign_support_request_id

    response = client.post(
        f"/api/v1/approvals/{pending_approval.id}/approve"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "approved"
    assert data["reviewed_by"] == str(authenticated_admin.id)
    assert data["support_request_id"] == str(support_request_id)
    assert data["decision_at"] is not None

    added_objects = [
        call.args[0]
        for call in mock_db.add.call_args_list
    ]

    support_request = next(
        obj for obj in added_objects
        if isinstance(obj, SupportRequest)
    )

    audit_log = next(
        obj for obj in added_objects
        if isinstance(obj, AuditLog)
    )

    assert support_request.status == "open"
    assert support_request.created_by == pending_approval.proposed_by
    assert support_request.title == "Laptop not working"

    assert audit_log.action == "support_request.approved"
    assert audit_log.entity_type == "approval"

    mock_db.commit.assert_called_once()
    mock_db.rollback.assert_not_called()


def test_admin_can_reject_employee_proposal(
    client,
    mock_db,
    authenticated_admin,
    pending_approval,
):
    configure_approval_query(mock_db, pending_approval)

    response = client.post(
        f"/api/v1/approvals/{pending_approval.id}/reject",
        json={
            "reason": "The issue has already been resolved."
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "rejected"
    assert data["rejection_reason"] == (
        "The issue has already been resolved."
    )
    assert data["reviewed_by"] == str(authenticated_admin.id)
    assert data["decision_at"] is not None
    assert data["support_request_id"] is None

    added_objects = [
        call.args[0]
        for call in mock_db.add.call_args_list
    ]

    assert any(
        isinstance(obj, AuditLog)
        and obj.action == "support_request.rejected"
        for obj in added_objects
    )

    assert not any(
        isinstance(obj, SupportRequest)
        for obj in added_objects
    )

    mock_db.commit.assert_called_once()


@pytest.mark.parametrize(
    "reason",
    [
        "",
        "   ",
    ],
)
def test_empty_rejection_reason_returns_422(
    client,
    mock_db,
    authenticated_admin,
    pending_approval,
    reason,
):
    response = client.post(
        f"/api/v1/approvals/{pending_approval.id}/reject",
        json={"reason": reason},
    )

    assert response.status_code == 422
    mock_db.scalars.assert_not_called()
    mock_db.commit.assert_not_called()


def test_employee_cannot_approve_own_proposal(
    client,
    mock_db,
    authenticated_employee,
    pending_approval,
):
    response = client.post(
        f"/api/v1/approvals/{pending_approval.id}/approve"
    )

    assert response.status_code == 403
    mock_db.scalars.assert_not_called()
    mock_db.commit.assert_not_called()


def test_employee_cannot_reject_own_proposal(
    client,
    mock_db,
    authenticated_employee,
    pending_approval,
):
    response = client.post(
        f"/api/v1/approvals/{pending_approval.id}/reject",
        json={"reason": "Not approved."},
    )

    assert response.status_code == 403
    mock_db.scalars.assert_not_called()
    mock_db.commit.assert_not_called()


def test_already_decided_proposal_returns_409(
    client,
    mock_db,
    authenticated_admin,
    pending_approval,
):
    pending_approval.status = "approved"

    configure_approval_query(mock_db, pending_approval)

    response = client.post(
        f"/api/v1/approvals/{pending_approval.id}/approve"
    )

    assert response.status_code == 409
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()


def test_viewer_cannot_approve_proposal(
    client,
    mock_db,
    test_user,
    pending_approval,
):
    test_user.role.name = "Viewer"

    app.dependency_overrides[get_current_user] = lambda: test_user

    try:
        response = client.post(
            f"/api/v1/approvals/{pending_approval.id}/approve"
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        test_user.role.name = "Employee"

    assert response.status_code == 403
    mock_db.scalars.assert_not_called()
    mock_db.commit.assert_not_called()


def test_approval_transaction_rolls_back_on_database_error(
    client,
    mock_db,
    authenticated_admin,
    pending_approval,
):
    configure_approval_query(mock_db, pending_approval)

    mock_db.commit.side_effect = SQLAlchemyError(
        "Database failure"
    )

    with pytest.raises(SQLAlchemyError):
        client.post(
            f"/api/v1/approvals/{pending_approval.id}/approve"
        )

    mock_db.rollback.assert_called_once()