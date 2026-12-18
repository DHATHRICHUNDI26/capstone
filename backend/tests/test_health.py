from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.endpoints import health
from app.core.dependencies import get_current_user
from app.main import app


def make_user(role_name):
    return SimpleNamespace(
        role=SimpleNamespace(name=role_name)
    )
def test_health_requires_authentication():
    client = TestClient(app)
    response = client.get("/api/v1/admin/health")
    assert response.status_code == 401
def test_health_requires_admin_role():
    app.dependency_overrides[get_current_user] = (
        lambda: make_user("Employee")
    )
    try:
        client = TestClient(app)
        response = client.get("/api/v1/admin/health")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.clear()
def test_health_returns_200_when_all_services_are_healthy(monkeypatch):
    app.dependency_overrides[get_current_user] = (
        lambda: make_user("Admin")
    )
    monkeypatch.setattr(
        health.engine,
        "connect",
        lambda: nullcontext(MagicMock()),
    )
    monkeypatch.setattr(
        health.vector_store.client,
        "heartbeat",
        lambda: 123,
    )
    try:
        client = TestClient(app)
        response = client.get("/api/v1/admin/health")
        assert response.status_code == 200
        assert response.json() == {
            "status": "healthy",
            "checks": {
                "application": "healthy",
                "postgresql": "healthy",
                "chromadb": "healthy",
            },
        }
    finally:
        app.dependency_overrides.clear()
def test_health_returns_503_when_postgresql_fails(monkeypatch):
    app.dependency_overrides[get_current_user] = (
        lambda: make_user("Admin")
    )
    def raise_database_error():
        raise SQLAlchemyError("Sensitive database details")
    monkeypatch.setattr(
        health.engine,
        "connect",
        raise_database_error,
    )
    monkeypatch.setattr(
        health.vector_store.client,
        "heartbeat",
        lambda: 123,
    )
    try:
        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/api/v1/admin/health")
        assert response.status_code == 503
        assert response.json()["checks"]["postgresql"] == "unhealthy"
        assert response.json()["checks"]["chromadb"] == "healthy"
        assert "Sensitive database details" not in response.text
    finally:
        app.dependency_overrides.clear()
def test_health_returns_503_when_chromadb_fails(monkeypatch):
    app.dependency_overrides[get_current_user] = (
        lambda: make_user("Admin")
    )
    monkeypatch.setattr(
        health.engine,
        "connect",
        lambda: nullcontext(MagicMock()),
    )
    def raise_chroma_error():
        raise RuntimeError("Sensitive ChromaDB details")
    monkeypatch.setattr(
        health.vector_store.client,
        "heartbeat",
        raise_chroma_error,
    )
    try:
        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/api/v1/admin/health")
        assert response.status_code == 503
        assert response.json()["checks"]["chromadb"] == "unhealthy"
        assert response.json()["checks"]["postgresql"] == "healthy"
        assert "Sensitive ChromaDB details" not in response.text
    finally:
        app.dependency_overrides.clear()
