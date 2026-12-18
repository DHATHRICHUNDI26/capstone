from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints import admin
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.main import app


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
def make_ai_usage_summary():
    return {
        "total_requests": 120,
        "successful_requests": 115,
        "failed_requests": 5,
        "input_tokens": 45000,
        "output_tokens": 18000,
        "total_tokens": 63000,
        "average_latency_ms": 820,
    }
def test_dashboard_requires_authentication():
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 401
def test_dashboard_rejects_non_admin():
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = (
        lambda: make_user("Employee")
    )
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 403
def test_admin_dashboard_returns_metrics(monkeypatch):
    db = MagicMock()
    db.scalar.side_effect = [25, 22, 40, 3]
    monkeypatch.setattr(
        admin,
        "_ai_usage_summary",
        lambda db, filters: make_ai_usage_summary(),
    )
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = (
        lambda: make_user("Admin")
    )
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 200
    assert response.json() == {
        "total_users": 25,
        "active_users": 22,
        "total_documents": 40,
        "pending_approvals": 3,
        "ai_usage": make_ai_usage_summary(),
    }
    assert db.scalar.call_count == 4
def test_admin_dashboard_handles_zero_counts(monkeypatch):
    db = MagicMock()
    db.scalar.side_effect = [None, None, None, None]
    zero_summary = {
        "total_requests": 0,
        "successful_requests": 0,
        "failed_requests": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "average_latency_ms": 0,
    }
    monkeypatch.setattr(
        admin,
        "_ai_usage_summary",
        lambda db, filters: zero_summary,
    )
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = (
        lambda: make_user("Admin")
    )
    response = TestClient(app).get("/api/v1/admin/dashboard")
    assert response.status_code == 200
    assert response.json() == {
        "total_users": 0,
        "active_users": 0,
        "total_documents": 0,
        "pending_approvals": 0,
        "ai_usage": zero_summary,
    }
    assert db.scalar.call_count == 4
