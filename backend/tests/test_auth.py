from app.core.rate_limiter import limiter
from app.core.dependencies import get_current_user
from app.core.security import create_access_token


def test_successful_login(client, mock_db, test_user):
    mock_db.scalar.return_value = test_user

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee@example.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "employee@example.com"
    assert data["user"]["role"] == "Employee"
    assert test_user.last_login_at is not None

    mock_db.commit.assert_called_once()


def test_invalid_credentials(client, mock_db, test_user):
    mock_db.scalar.return_value = test_user

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_inactive_account_login(client, mock_db, test_user):
    test_user.is_active = False
    mock_db.scalar.return_value = test_user

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "employee@example.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Account is inactive"


def test_missing_token_returns_401(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_valid_token_returns_user_profile(
    client,
    mock_db,
    test_user,
):
    mock_db.scalar.return_value = test_user

    token = create_access_token(str(test_user.id))

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == str(test_user.id)
    assert data["full_name"] == "Test Employee"
    assert data["email"] == "employee@example.com"
    assert data["role"] == "Employee"
    assert data["is_active"] is True


def test_inactive_account_profile_returns_403(
    client,
    mock_db,
    test_user,
):
    test_user.is_active = False
    mock_db.scalar.return_value = test_user

    token = create_access_token(str(test_user.id))

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Account is inactive"
def test_login_rate_limit(client, mock_db):
    limiter._storage.reset()
    mock_db.scalar.return_value = None

    try:
        responses = [
            client.post(
                "/api/v1/auth/login",
                json={
                    "email": "employee@example.com",
                    "password": "WrongPassword123!",
                },
            )
            for _ in range(6)
        ]

        assert [response.status_code for response in responses] == [
            401, 401, 401, 401, 401, 429
        ]

    finally:
        limiter._storage.reset()