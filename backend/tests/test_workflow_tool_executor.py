from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.support_request import SupportRequest
from app.services import workflow_tool_executor
from app.services.workflow_tool_executor import execute_workflow_tool


@pytest.fixture
def employee(test_user):
    return test_user
def test_create_support_request_delegates_to_existing_approval_workflow(
    mock_db, employee, monkeypatch
):
    approval_id = uuid4()
    expected = SimpleNamespace(
        approval_id=approval_id,
        status="pending",
    )
    captured = {}
    def mock_proposal(**kwargs):
        captured.update(kwargs)
        return expected
    monkeypatch.setattr(
        workflow_tool_executor,
        "create_support_request_proposal_record",
        mock_proposal,
    )
    request = MagicMock()
    result = execute_workflow_tool(
        function_name="create_support_request",
        arguments={
            "title": "Laptop issue",
            "description": "Laptop does not start.",
            "category": "Technical",
            "priority": "High",
        },
        db=mock_db,
        current_user=employee,
        request=request,
    )
    assert result["success"] is True
    assert result["approval_id"] == str(approval_id)
    assert result["status"] == "pending"
    assert captured["db"] is mock_db
    assert captured["current_user"] is employee
    assert captured["request"] is request
    assert not hasattr(expected, "created_by")
def test_non_employee_cannot_create_support_request_proposal(
    mock_db,
):
    viewer = SimpleNamespace(
        id=uuid4(),
        role=SimpleNamespace(name="Viewer"),
    )
    with pytest.raises(HTTPException) as exc:
        execute_workflow_tool(
            "create_support_request",
            {
                "title": "Laptop issue",
                "description": "Laptop does not start.",
                "category": "Technical",
                "priority": "High",
            },
            mock_db,
            viewer,
            MagicMock(),
        )
    assert exc.value.status_code == 403
def test_invalid_proposal_arguments_are_rejected(
    mock_db, employee
):
    with pytest.raises(HTTPException) as exc:
        execute_workflow_tool(
            "create_support_request",
            {
                "title": "",
                "description": "Laptop does not start.",
                "category": "Technical",
                "priority": "High",
            },
            mock_db,
            employee,
            MagicMock(),
        )
    assert exc.value.status_code == 400
def test_unknown_function_is_rejected(mock_db, employee):
    with pytest.raises(HTTPException) as exc:
        execute_workflow_tool(
            "unknown_function",
            {},
            mock_db,
            employee,
            MagicMock(),
        )
    assert exc.value.status_code == 400
def test_status_lookup_rejects_unauthorized_role(mock_db):
    viewer = SimpleNamespace(
        id=uuid4(),
        role=SimpleNamespace(name="Viewer"),
    )
    with pytest.raises(HTTPException) as exc:
        execute_workflow_tool(
            "get_support_request_status",
            {"support_request_id": str(uuid4())},
            mock_db,
            viewer,
            MagicMock(),
        )
    assert exc.value.status_code == 403
def test_status_lookup_rejects_invalid_uuid(mock_db, employee):
    with pytest.raises(HTTPException) as exc:
        execute_workflow_tool(
            "get_support_request_status",
            {"support_request_id": "invalid-id"},
            mock_db,
            employee,
            MagicMock(),
        )
    assert exc.value.status_code == 400
def test_status_lookup_restricts_employee_to_own_requests(
    mock_db, employee
):
    request_id = uuid4()
    query = MagicMock()
    mock_db.query.return_value.filter.return_value = query
    query.filter.return_value = query
    query.first.return_value = None
    with pytest.raises(HTTPException) as exc:
        execute_workflow_tool(
            "get_support_request_status",
            {"support_request_id": str(request_id)},
            mock_db,
            employee,
            MagicMock(),
        )
    assert exc.value.status_code == 404
    mock_db.query.assert_called_once_with(SupportRequest)
    assert mock_db.query.return_value.filter.call_count == 1
    assert query.filter.call_count == 1
def test_status_lookup_returns_authorized_request(
    mock_db, employee
):
    request_id = uuid4()
    support_request = SimpleNamespace(
        id=request_id,
        status="open",
    )
    query = MagicMock()
    mock_db.query.return_value.filter.return_value = query
    query.filter.return_value = query
    query.first.return_value = support_request
    result = execute_workflow_tool(
        "get_support_request_status",
        {"support_request_id": str(request_id)},
        mock_db,
        employee,
        MagicMock(),
    )
    assert result == {
        "success": True,
        "support_request_id": str(request_id),
        "status": "open",
    }
