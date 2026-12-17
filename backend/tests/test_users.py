from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
import pytest
from app.core.security import create_access_token
def make_user(role_name="Employee"):
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        password_hash="this-must-not-be-exposed",
        role=SimpleNamespace(name=role_name),
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )
def auth_headers(user):
    token = create_access_token(str(user.id))
    return {"Authorization": f"Bearer {token}"}
def test_admin_can_list_users(client, mock_db):
    admin = make_user("Admin")
    employee = make_user("Employee")
    mock_db.scalar.side_effect = [admin, 1]
    mock_db.scalars.return_value.all.return_value = [employee]
    response = client.get(
        "/api/v1/users",
        headers=auth_headers(admin),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_pages"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == str(employee.id)
    assert data["items"][0]["role"] == "Employee"
    assert "password_hash" not in data["items"][0]
@pytest.mark.parametrize("role_name", ["Employee", "Viewer"])
def test_non_admin_cannot_list_users(client, mock_db, role_name):
    user = make_user(role_name)
    mock_db.scalar.return_value = user
    response = client.get(
        "/api/v1/users",
        headers=auth_headers(user),
    )
    assert response.status_code == 403
def test_missing_token_returns_401(client):
    response = client.get("/api/v1/users")
    assert response.status_code == 401
def test_user_list_pagination(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.side_effect = [admin, 45]
    mock_db.scalars.return_value.all.return_value = []
    response = client.get(
        "/api/v1/users?page=2&page_size=10",
        headers=auth_headers(admin),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 45
    assert data["page"] == 2
    assert data["page_size"] == 10
    assert data["total_pages"] == 5
@pytest.mark.parametrize(
    "query",
    [
        "?page=0",
        "?page=-1",
        "?page_size=0",
        "?page_size=101",
    ],
)
def test_invalid_pagination_returns_422(client, mock_db, query):
    admin = make_user("Admin")
    mock_db.scalar.return_value = admin
    response = client.get(
        f"/api/v1/users{query}",
        headers=auth_headers(admin),
    )
    assert response.status_code == 422
def test_empty_user_list(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.side_effect = [admin, 0]
    mock_db.scalars.return_value.all.return_value = []
    response = client.get(
        "/api/v1/users",
        headers=auth_headers(admin),
    )
    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 20,
        "total_pages": 0,
    }
from app.core.security import verify_password
def test_admin_can_create_user(client, mock_db):
    admin = make_user("Admin")
    role = SimpleNamespace(id=2, name="Employee")
    mock_db.scalar.side_effect = [admin, None, role]
    mock_db.refresh.side_effect = lambda user: setattr(user, "id", uuid4())
    response = client.post(
        "/api/v1/users",
        headers=auth_headers(admin),
        json={
            "full_name": "New Employee",
            "email": "new@example.com",
            "password": "SecurePassword123!",
            "role": "Employee",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["full_name"] == "New Employee"
    assert data["email"] == "new@example.com"
    assert data["role"] == "Employee"
    assert data["is_active"] is True
    assert "password" not in data
    assert "password_hash" not in data
    created_user = mock_db.add.call_args.args[0]
    assert created_user.role_id == 2
    assert created_user.is_active is True
    assert created_user.password_hash != "SecurePassword123!"
    assert verify_password(
        "SecurePassword123!",
        created_user.password_hash,
    )
    mock_db.commit.assert_called_once()
def test_duplicate_email_returns_409(client, mock_db):
    admin = make_user("Admin")
    existing_user = make_user()
    mock_db.scalar.side_effect = [admin, existing_user]
    response = client.post(
        "/api/v1/users",
        headers=auth_headers(admin),
        json={
            "full_name": "Duplicate User",
            "email": "test@example.com",
            "password": "SecurePassword123!",
            "role": "Employee",
        },
    )
    assert response.status_code == 409
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()
def test_unknown_role_returns_422(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.side_effect = [admin, None, None]
    response = client.post(
        "/api/v1/users",
        headers=auth_headers(admin),
        json={
            "full_name": "New Employee",
            "email": "new@example.com",
            "password": "SecurePassword123!",
            "role": "UnknownRole",
        },
    )
    assert response.status_code == 422
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()
@pytest.mark.parametrize("role_name", ["Employee", "Viewer"])
def test_non_admin_cannot_create_user(client, mock_db, role_name):
    user = make_user(role_name)
    mock_db.scalar.return_value = user
    response = client.post(
        "/api/v1/users",
        headers=auth_headers(user),
        json={
            "full_name": "New Employee",
            "email": "new@example.com",
            "password": "SecurePassword123!",
            "role": "Employee",
        },
    )
    assert response.status_code == 403
    mock_db.add.assert_not_called()
def test_missing_token_cannot_create_user(client):
    response = client.post(
        "/api/v1/users",
        json={
            "full_name": "New Employee",
            "email": "new@example.com",
            "password": "SecurePassword123!",
            "role": "Employee",
        },
    )
    assert response.status_code == 401
def test_create_user_rejects_invalid_payload(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.return_value = admin
    response = client.post(
        "/api/v1/users",
        headers=auth_headers(admin),
        json={
            "full_name": "",
            "email": "invalid-email",
            "password": "",
            "role": "Employee",
        },
    )
    assert response.status_code == 422
    mock_db.add.assert_not_called()
from datetime import datetime, timezone
def test_admin_can_get_user_details(client, mock_db):
    admin = make_user("Admin")
    employee = make_user("Employee")
    employee.created_at = datetime.now(timezone.utc)
    mock_db.scalar.side_effect = [admin, employee]
    response = client.get(
        f"/api/v1/users/{employee.id}",
        headers=auth_headers(admin),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(employee.id)
    assert data["full_name"] == employee.full_name
    assert data["email"] == employee.email
    assert data["role"] == "Employee"
    assert data["is_active"] is True
    assert "created_at" in data
    assert "password_hash" not in data
    assert "password" not in data
def test_get_unknown_user_returns_404(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.side_effect = [admin, None]
    response = client.get(
        f"/api/v1/users/{uuid4()}",
        headers=auth_headers(admin),
    )
    assert response.status_code == 404
@pytest.mark.parametrize("role_name", ["Employee", "Viewer"])
def test_non_admin_cannot_get_user_details(
    client,
    mock_db,
    role_name,
):
    user = make_user(role_name)
    mock_db.scalar.return_value = user
    response = client.get(
        f"/api/v1/users/{uuid4()}",
        headers=auth_headers(user),
    )
    assert response.status_code == 403
def test_missing_token_cannot_get_user_details(client):
    response = client.get(f"/api/v1/users/{uuid4()}")
    assert response.status_code == 401
def test_admin_can_change_user_role(client, mock_db):
    admin = make_user("Admin")
    employee = make_user("Employee")
    viewer_role = SimpleNamespace(id=3, name="Viewer")
    mock_db.scalar.side_effect = [admin, employee, viewer_role]
    response = client.patch(
        f"/api/v1/users/{employee.id}/role",
        headers=auth_headers(admin),
        json={"role": "Viewer"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(employee.id)
    assert data["role"] == "Viewer"
    assert "password_hash" not in data
    assert employee.role_id == 3
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once_with(employee)
def test_change_role_unknown_user_returns_404(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.side_effect = [admin, None]
    response = client.patch(
        f"/api/v1/users/{uuid4()}/role",
        headers=auth_headers(admin),
        json={"role": "Viewer"},
    )
    assert response.status_code == 404
    mock_db.commit.assert_not_called()
def test_change_role_unknown_role_returns_422(client, mock_db):
    admin = make_user("Admin")
    employee = make_user("Employee")
    mock_db.scalar.side_effect = [admin, employee, None]
    response = client.patch(
        f"/api/v1/users/{employee.id}/role",
        headers=auth_headers(admin),
        json={"role": "UnknownRole"},
    )
    assert response.status_code == 422
    mock_db.commit.assert_not_called()
@pytest.mark.parametrize("role_name", ["Employee", "Viewer"])
def test_non_admin_cannot_change_user_role(
    client,
    mock_db,
    role_name,
):
    user = make_user(role_name)
    mock_db.scalar.return_value = user
    response = client.patch(
        f"/api/v1/users/{uuid4()}/role",
        headers=auth_headers(user),
        json={"role": "Viewer"},
    )
    assert response.status_code == 403
    mock_db.commit.assert_not_called()
def test_missing_token_cannot_change_user_role(client):
    response = client.patch(
        f"/api/v1/users/{uuid4()}/role",
        json={"role": "Viewer"},
    )
    assert response.status_code == 401
def test_change_role_rejects_invalid_payload(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.return_value = admin
    response = client.patch(
        f"/api/v1/users/{uuid4()}/role",
        headers=auth_headers(admin),
        json={"role": ""},
    )
    assert response.status_code == 422
    mock_db.commit.assert_not_called()

def test_admin_can_deactivate_user(client, mock_db):
    admin = make_user("Admin")
    employee = make_user("Employee")
    mock_db.scalar.side_effect = [admin, employee]
    response = client.patch(
        f"/api/v1/users/{employee.id}/status",
        headers=auth_headers(admin),
        json={"is_active": False},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(employee.id)
    assert data["is_active"] is False
    assert data["role"] == "Employee"
    assert "password_hash" not in data
    assert employee.is_active is False
    assert mock_db.commit.call_count == 1
    mock_db.refresh.assert_called_once_with(employee)
def test_admin_can_activate_user(client, mock_db):
    admin = make_user("Admin")
    employee = make_user("Employee")
    employee.is_active = False
    mock_db.scalar.side_effect = [admin, employee]
    response = client.patch(
        f"/api/v1/users/{employee.id}/status",
        headers=auth_headers(admin),
        json={"is_active": True},
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is True
    assert employee.is_active is True
    mock_db.commit.assert_called_once()
def test_change_status_unknown_user_returns_404(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.side_effect = [admin, None]
    response = client.patch(
        f"/api/v1/users/{uuid4()}/status",
        headers=auth_headers(admin),
        json={"is_active": False},
    )
    assert response.status_code == 404
    mock_db.commit.assert_not_called()
@pytest.mark.parametrize("role_name", ["Employee", "Viewer"])
def test_non_admin_cannot_change_user_status(
    client,
    mock_db,
    role_name,
):
    user = make_user(role_name)
    mock_db.scalar.return_value = user
    response = client.patch(
        f"/api/v1/users/{uuid4()}/status",
        headers=auth_headers(user),
        json={"is_active": False},
    )
    assert response.status_code == 403
    mock_db.commit.assert_not_called()
def test_missing_token_cannot_change_user_status(client):
    response = client.patch(
        f"/api/v1/users/{uuid4()}/status",
        json={"is_active": False},
    )
    assert response.status_code == 401
def test_change_status_rejects_invalid_payload(client, mock_db):
    admin = make_user("Admin")
    mock_db.scalar.return_value = admin
    response = client.patch(
        f"/api/v1/users/{uuid4()}/status",
        headers=auth_headers(admin),
        json={"is_active": "invalid"},
    )
    assert response.status_code == 422
    mock_db.commit.assert_not_called()
