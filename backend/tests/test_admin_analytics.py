from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
import pytest
from app.core.dependencies import get_current_user
from app.main import app
@pytest.fixture
def authenticated_admin(admin_user):
    app.dependency_overrides[get_current_user] = lambda: admin_user
    yield admin_user
    app.dependency_overrides.pop(get_current_user, None)
@pytest.fixture
def authenticated_employee(test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user
    yield test_user
    app.dependency_overrides.pop(get_current_user, None)
def make_query_result(rows=None, single=None):
    result = SimpleNamespace(
        mappings=lambda: SimpleNamespace(
            all=lambda: rows or [],
            one=lambda: single,
        )
    )
    return result
def test_ai_usage_requires_authentication(client):
    response = client.get("/api/v1/admin/ai-usage")
    assert response.status_code == 401
def test_ai_usage_rejects_non_admin(
    client,
    authenticated_employee,
):
    response = client.get("/api/v1/admin/ai-usage")
    assert response.status_code == 403
def test_ai_usage_returns_summary_groupings_and_records(
    client,
    mock_db,
    authenticated_admin,
):
    usage_id = uuid4()
    user_id = uuid4()
    created_at = datetime.now(timezone.utc)
    summary = {
        "total_requests": 2,
        "successful_requests": 1,
        "failed_requests": 1,
        "input_tokens": 100,
        "output_tokens": 50,
        "average_latency_ms": 400,
    }
    model_rows = [
        {
            "model_name": "gemini-3.5-flash-lite",
            "requests": 2,
            "input_tokens": 100,
            "output_tokens": 50,
        }
    ]
    operation_rows = [
        {
            "operation": "answer-generation",
            "requests": 2,
            "input_tokens": 100,
            "output_tokens": 50,
        }
    ]
    usage_record = SimpleNamespace(
        id=usage_id,
        user_id=user_id,
        model_name="gemini-3.5-flash-lite",
        operation="answer-generation",
        input_tokens=100,
        output_tokens=50,
        latency_ms=400,
        status="success",
        created_at=created_at,
    )
    mock_db.execute.side_effect = [
        make_query_result(single=summary),
        make_query_result(rows=model_rows),
        make_query_result(rows=operation_rows),
    ]
    mock_db.scalar.return_value = 2
    mock_db.scalars.return_value.all.return_value = [usage_record]
    response = client.get(
        "/api/v1/admin/ai-usage",
        params={
            "model_name": "gemini-3.5-flash-lite",
            "operation": "answer-generation",
            "status": "success",
            "page": 1,
            "page_size": 20,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["summary"] == {
        **summary,
        "total_tokens": 150,
    }
    assert data["by_model"] == model_rows
    assert data["by_operation"] == operation_rows
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == str(usage_id)
    assert data["items"][0]["user_id"] == str(user_id)
    assert data["items"][0]["total_tokens"] == 150
    assert data["total"] == 2
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_pages"] == 1
    assert data["cost_tracking_configured"] is False
def test_ai_usage_rejects_invalid_date_range(
    client,
    mock_db,
    authenticated_admin,
):
    response = client.get(
        "/api/v1/admin/ai-usage",
        params={
            "start_date": "2026-12-20T00:00:00Z",
            "end_date": "2026-12-10T00:00:00Z",
        },
    )
    assert response.status_code == 422
    mock_db.execute.assert_not_called()
def test_audit_logs_requires_authentication(client):
    response = client.get("/api/v1/admin/audit-logs")
    assert response.status_code == 401
def test_audit_logs_rejects_non_admin(
    client,
    authenticated_employee,
):
    response = client.get("/api/v1/admin/audit-logs")
    assert response.status_code == 403
def test_audit_logs_returns_paginated_records(
    client,
    mock_db,
    authenticated_admin,
):
    audit_id = uuid4()
    user_id = uuid4()
    entity_id = uuid4()
    created_at = datetime.now(timezone.utc)
    audit_record = SimpleNamespace(
        id=audit_id,
        user_id=user_id,
        action="support_request.approved",
        entity_type="approval",
        entity_id=entity_id,
        details={"status": "approved"},
        ip_address="127.0.0.1",
        created_at=created_at,
    )
    mock_db.scalar.return_value = 1
    mock_db.scalars.return_value.all.return_value = [audit_record]
    response = client.get(
        "/api/v1/admin/audit-logs",
        params={
            "action": "support_request.approved",
            "entity_type": "approval",
            "page": 1,
            "page_size": 20,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_pages"] == 1
    assert len(data["items"]) == 1
    item = data["items"][0]
    assert item["id"] == str(audit_id)
    assert item["user_id"] == str(user_id)
    assert item["action"] == "support_request.approved"
    assert item["entity_type"] == "approval"
    assert item["entity_id"] == str(entity_id)
    assert item["details"] == {"status": "approved"}
    assert item["ip_address"] == "127.0.0.1"
def test_audit_logs_rejects_invalid_date_range(
    client,
    mock_db,
    authenticated_admin,
):
    response = client.get(
        "/api/v1/admin/audit-logs",
        params={
            "start_date": "2026-12-20T00:00:00Z",
            "end_date": "2026-12-10T00:00:00Z",
        },
    )
    assert response.status_code == 422
    mock_db.scalar.assert_not_called()
    mock_db.scalars.assert_not_called()
def test_document_processing_logs_requires_authentication(client):
    response = client.get(
        "/api/v1/admin/document-processing-logs"
    )
    assert response.status_code == 401


def test_document_processing_logs_rejects_non_admin(
    client,
    authenticated_employee,
):
    response = client.get(
        "/api/v1/admin/document-processing-logs"
    )
    assert response.status_code == 403


def test_document_processing_logs_returns_paginated_records(
    client,
    mock_db,
    authenticated_admin,
):
    log_id = uuid4()
    document_id = uuid4()
    started_at = datetime.now(timezone.utc)

    processing_log = SimpleNamespace(
        id=log_id,
        document_id=document_id,
        attempt_number=1,
        status="failed",
        started_at=started_at,
        completed_at=started_at,
        error_message="Unable to process document",
    )

    row = SimpleNamespace(
        DocumentProcessingLog=processing_log,
        document_title="Employee Handbook",
        original_filename="handbook.pdf",
    )

    mock_db.scalar.return_value = 1
    mock_db.execute.return_value.all.return_value = [row]

    response = client.get(
        "/api/v1/admin/document-processing-logs",
        params={
            "status": "failed",
            "document_id": str(document_id),
            "page": 1,
            "page_size": 20,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_pages"] == 1

    item = data["items"][0]

    assert item["id"] == str(log_id)
    assert item["document_id"] == str(document_id)
    assert item["document_title"] == "Employee Handbook"
    assert item["original_filename"] == "handbook.pdf"
    assert item["attempt_number"] == 1
    assert item["status"] == "failed"
    assert item["error_message"] == "Unable to process document"


def test_document_processing_logs_rejects_invalid_date_range(
    client,
    mock_db,
    authenticated_admin,
):
    response = client.get(
        "/api/v1/admin/document-processing-logs",
        params={
            "start_date": "2026-12-20T00:00:00Z",
            "end_date": "2026-12-10T00:00:00Z",
        },
    )

    assert response.status_code == 422
    mock_db.scalar.assert_not_called()
    mock_db.execute.assert_not_called()


def test_document_processing_logs_rejects_invalid_status(
    client,
    authenticated_admin,
):
    response = client.get(
        "/api/v1/admin/document-processing-logs",
        params={"status": "unknown"},
    )

    assert response.status_code == 422


def test_document_processing_logs_returns_empty_results(
    client,
    mock_db,
    authenticated_admin,
):
    mock_db.scalar.return_value = 0
    mock_db.execute.return_value.all.return_value = []

    response = client.get(
        "/api/v1/admin/document-processing-logs"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 0
    assert data["total_pages"] == 0