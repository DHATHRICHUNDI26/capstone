from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.database import get_db
from app.core.security import get_password_hash
from app.main import app


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def test_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test Employee",
        email="employee@example.com",
        password_hash=get_password_hash("TestPassword123!"),
        is_active=True,
        role=SimpleNamespace(name="Employee"),
        last_login_at=None,
    )
@pytest.fixture
def admin_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test Admin",
        email="admin@example.com",
        password_hash=get_password_hash("TestPassword123!"),
        is_active=True,
        role=SimpleNamespace(name="Admin"),
        last_login_at=None,
    )

@pytest.fixture
def client(mock_db):
    def override_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()