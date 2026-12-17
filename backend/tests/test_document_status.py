from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
import pytest
from fastapi import HTTPException
from app.api.v1.endpoints.documents import (
    get_document_processing_status,
)
from app.models.document import Document
from app.models.document_processing_log import DocumentProcessingLog
from app.models.document_role_permissions import DocumentRolePermission
class FakeQuery:
    def __init__(self, model):
        self.model = model
    def where(self, *args):
        return self
    def order_by(self, *args):
        return self
    def limit(self, value):
        return self
class FakeSession:
    def __init__(self, results):
        self.results = list(results)
    def scalar(self, query):
        return self.results.pop(0)
@pytest.fixture
def document():
    return SimpleNamespace(
        id=uuid4(),
        processing_status="completed",
        error_message=None,
    )
@pytest.fixture
def processing_attempt():
    return SimpleNamespace(
        attempt_number=1,
        status="completed",
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        error_message=None,
    )
def make_user(role_name, role_id=2):
    return SimpleNamespace(
        id=uuid4(),
        role_id=role_id,
        role=SimpleNamespace(name=role_name),
    )
def test_admin_can_access_any_document(
    monkeypatch,
    document,
    processing_attempt,
):
    db = FakeSession([document, processing_attempt])
    admin = make_user("Admin", role_id=1)
    result = get_document_processing_status(
        document_id=document.id,
        db=db,
        current_user=admin,
    )
    assert result.document_id == document.id
    assert result.processing_status == "completed"
    assert result.latest_attempt.attempt_number == 1
def test_employee_with_permission_can_access_document(
    document,
    processing_attempt,
):
    db = FakeSession([
        document,
        uuid4(),
        processing_attempt,
    ])
    employee = make_user("Employee", role_id=2)
    result = get_document_processing_status(
        document_id=document.id,
        db=db,
        current_user=employee,
    )
    assert result.document_id == document.id
    assert result.processing_status == "completed"
    assert result.latest_attempt.status == "completed"
def test_employee_without_permission_gets_forbidden(document):
    db = FakeSession([document, None])
    employee = make_user("Employee", role_id=2)
    with pytest.raises(HTTPException) as exc_info:
        get_document_processing_status(
            document_id=document.id,
            db=db,
            current_user=employee,
        )
    assert exc_info.value.status_code == 403
def test_missing_document_returns_not_found():
    db = FakeSession([None])
    employee = make_user("Employee")
    with pytest.raises(HTTPException) as exc_info:
        get_document_processing_status(
            document_id=uuid4(),
            db=db,
            current_user=employee,
        )
    assert exc_info.value.status_code == 404
def test_document_without_processing_attempt(
    document,
):
    db = FakeSession([
        document,
        None,
        None,
    ])
    admin = make_user("Admin", role_id=1)
    result = get_document_processing_status(
        document_id=document.id,
        db=db,
        current_user=admin,
    )
    assert result.document_id == document.id
    assert result.processing_status == "completed"
    assert result.latest_attempt is None
