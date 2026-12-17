from types import SimpleNamespace
from uuid import uuid4
from app.core.dependencies import get_current_user
def test_viewer_cannot_upload_document(client):
    viewer = SimpleNamespace(
        id=uuid4(),
        full_name="Test Viewer",
        email="viewer@example.com",
        is_active=True,
        role=SimpleNamespace(name="Viewer"),
    )
    app = client.app
    app.dependency_overrides[get_current_user] = lambda: viewer
    response = client.post(
        "/api/v1/documents",
        files={
            "file": (
                "test.txt",
                b"Viewer upload access test",
                "text/plain",
            )
        },
    )
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to perform this action"
    )
import pytest
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
from app.core.dependencies import get_current_user
from app.api.v1.endpoints import documents
def test_database_failure_removes_saved_file(
    client,
    mock_db,
    monkeypatch,
    tmp_path,
):
    employee = SimpleNamespace(
        id=uuid4(),
        full_name="Test Employee",
        email="employee@example.com",
        is_active=True,
        role=SimpleNamespace(name="Employee"),
    )
    client.app.dependency_overrides[get_current_user] = (
        lambda: employee
    )
    saved_file = tmp_path / "database_failure_test.txt"
    saved_file.write_text("Database failure cleanup test")
    mock_db.scalar.return_value = None
    mock_db.commit.side_effect = RuntimeError(
        "Simulated database failure"
    )
    def mock_save_document_file(file_object, extension):
        return str(saved_file), "test_hash", saved_file.stat().st_size
    monkeypatch.setattr(
        documents,
        "save_document_file",
        mock_save_document_file,
    )
    with pytest.raises(RuntimeError, match="Simulated database failure"):
        client.post(
            "/api/v1/documents",
            files={
                "file": (
                    "database_failure_test.txt",
                    b"Database failure cleanup test",
                    "text/plain",
                )
            },
        )
    mock_db.rollback.assert_called_once()
    assert not saved_file.exists()
