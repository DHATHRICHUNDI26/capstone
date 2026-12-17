from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.core.dependencies import get_current_user
@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()
def make_user(role_name):
    return SimpleNamespace(
        id="test-user",
        is_active=True,
        role=SimpleNamespace(name=role_name),
    )
def test_dashboard_requires_authentication():
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 401
def test_dashboard_rejects_non_admin():
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: make_user("Employee")
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 403
def test_admin_dashboard_returns_metrics():
    db = MagicMock()
    db.scalar.side_effect = [25, 22, 40, 3]
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: make_user("Admin")
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 200
    assert response.json() == {
        "total_users": 25,
        "active_users": 22,
        "total_documents": 40,
        "pending_approvals": 3,
    }
    assert db.scalar.call_count == 4
def test_admin_dashboard_handles_zero_counts():
    db = MagicMock()
    db.scalar.side_effect = [None, None, None, None]
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: make_user("Admin")
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 200
    assert response.json() == {
        "total_users": 0,
        "active_users": 0,
        "total_documents": 0,
        "pending_approvals": 0,
    }
