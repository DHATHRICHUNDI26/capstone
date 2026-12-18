
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.security import create_access_token


def make_user(role_name="Employee", role_id=2):
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        password_hash="test-hash",          # noqa: S106
        role_id=role_id,
        role=SimpleNamespace(name=role_name),
        is_active=True,
    )


def make_document():
    return SimpleNamespace(
        id=uuid4(),
        title="Employee Handbook",
        original_filename="handbook.pdf",
        file_type="pdf",
        file_size=2048,
        uploaded_by=uuid4(),
        processing_status="completed",
        created_at=datetime.now(UTC),
    )


def auth_headers(user):
    token = create_access_token(str(user.id))
    return {"Authorization": f"Bearer {token}"}


def test_admin_can_list_all_documents(client, mock_db):
    admin = make_user("Admin", 1)
    document = make_document()
    mock_db.scalar.side_effect = [admin, 1]
    mock_db.scalars.return_value.all.return_value = [document]

    response = client.get(
        "/api/v1/documents",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_pages"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == str(document.id)
    assert data["items"][0]["title"] == "Employee Handbook"

    # Admin listing must not require a role-permission filter.
    document_query = mock_db.scalars.call_args.args[0]
    assert "document_role_permissions" not in str(document_query)


@pytest.mark.parametrize(
    "role_name,role_id",
    [
        ("Employee", 2),
        ("Viewer", 3),
    ],
)
def test_non_admin_document_list_uses_role_permissions(
    client,
    mock_db,
    role_name,
    role_id,
):
    user = make_user(role_name, role_id)
    document = make_document()
    mock_db.scalar.side_effect = [user, 1]
    mock_db.scalars.return_value.all.return_value = [document]

    response = client.get(
        "/api/v1/documents",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    document_query = mock_db.scalars.call_args.args[0]
    query_text = str(document_query)
    assert "document_role_permissions" in query_text
    assert "role_id" in query_text
    assert "EXISTS" in query_text.upper()


def test_document_list_pagination(client, mock_db):
    admin = make_user("Admin", 1)
    mock_db.scalar.side_effect = [admin, 45]
    mock_db.scalars.return_value.all.return_value = []

    response = client.get(
        "/api/v1/documents?page=2&page_size=10",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 45
    assert data["page"] == 2
    assert data["page_size"] == 10
    assert data["total_pages"] == 5


def test_empty_document_list(client, mock_db):
    admin = make_user("Admin", 1)
    mock_db.scalar.side_effect = [admin, 0]
    mock_db.scalars.return_value.all.return_value = []

    response = client.get(
        "/api/v1/documents",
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


@pytest.mark.parametrize(
    "query",
    [
        "?page=0",
        "?page=-1",
        "?page_size=0",
        "?page_size=101",
    ],
)
def test_invalid_document_pagination_returns_422(
    client,
    query,
):
    admin = make_user("Admin", 1)

    response = client.get(
        f"/api/v1/documents{query}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 422


def test_missing_token_cannot_list_documents(client):
    response = client.get("/api/v1/documents")
    assert response.status_code == 401


def test_admin_can_get_document_details(client, mock_db):
    admin = make_user("Admin", 1)
    document = make_document()
    document.error_message = None
    document.updated_at = datetime.now(UTC)
    mock_db.scalar.side_effect = [admin, document]

    response = client.get(
        f"/api/v1/documents/{document.id}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(document.id)
    assert data["title"] == document.title
    assert data["original_filename"] == document.original_filename
    assert data["processing_status"] == "completed"
    assert data["error_message"] is None
    assert "file_path" not in data
    assert "file_hash" not in data


def test_employee_with_permission_can_get_document_details(
    client,
    mock_db,
):
    employee = make_user("Employee", 2)
    document = make_document()
    document.error_message = None
    document.updated_at = datetime.now(UTC)
    mock_db.scalar.side_effect = [
        employee,
        document,
        SimpleNamespace(id=uuid4()),
    ]

    response = client.get(
        f"/api/v1/documents/{document.id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(document.id)


def test_viewer_without_permission_cannot_get_document_details(
    client,
    mock_db,
):
    viewer = make_user("Viewer", 3)
    document = make_document()
    mock_db.scalar.side_effect = [
        viewer,
        document,
        None,
    ]

    response = client.get(
        f"/api/v1/documents/{document.id}",
        headers=auth_headers(viewer),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to access this document"
    )


def test_missing_document_details_returns_404(client, mock_db):
    admin = make_user("Admin", 1)
    mock_db.scalar.side_effect = [admin, None]

    response = client.get(
        f"/api/v1/documents/{uuid4()}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"


def test_missing_token_cannot_get_document_details(client):
    response = client.get(
        f"/api/v1/documents/{uuid4()}"
    )
    assert response.status_code == 401


def test_admin_can_update_document_permissions(client, mock_db):
    admin = make_user("Admin", 1)
    document = make_document()

    mock_db.scalar.side_effect = [admin, document]
    mock_db.scalars.return_value.all.return_value = [2, 3]

    response = client.patch(
        f"/api/v1/documents/{document.id}/permissions",
        headers=auth_headers(admin),
        json={"role_ids": [2, 3]},
    )

    assert response.status_code == 200
    assert response.json() == {
        "document_id": str(document.id),
        "role_ids": [2, 3],
    }

    # Existing permissions are deleted before new ones are inserted.
    delete_query = mock_db.execute.call_args.args[0]
    assert "DELETE" in str(delete_query).upper()

    assert mock_db.add.call_count == 2
    assert mock_db.commit.called


def test_empty_role_ids_revoke_all_permissions(client, mock_db):
    admin = make_user("Admin", 1)
    document = make_document()

    mock_db.scalar.side_effect = [admin, document]

    response = client.patch(
        f"/api/v1/documents/{document.id}/permissions",
        headers=auth_headers(admin),
        json={"role_ids": []},
    )

    assert response.status_code == 200
    assert response.json() == {
        "document_id": str(document.id),
        "role_ids": [],
    }

    mock_db.execute.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.add.assert_not_called()


def test_invalid_role_ids_return_422(client, mock_db):
    admin = make_user("Admin", 1)
    document = make_document()

    mock_db.scalar.side_effect = [admin, document]
    mock_db.scalars.return_value.all.return_value = [2]

    response = client.patch(
        f"/api/v1/documents/{document.id}/permissions",
        headers=auth_headers(admin),
        json={"role_ids": [2, 99]},
    )

    assert response.status_code == 422
    mock_db.execute.assert_not_called()
    mock_db.commit.assert_not_called()


def test_duplicate_role_ids_return_422(client, mock_db):
    admin = make_user("Admin", 1)
    document = make_document()

    mock_db.scalar.side_effect = [admin, document]

    response = client.patch(
        f"/api/v1/documents/{document.id}/permissions",
        headers=auth_headers(admin),
        json={"role_ids": [2, 2]},
    )

    assert response.status_code == 422
    mock_db.execute.assert_not_called()
    mock_db.commit.assert_not_called()


def test_missing_document_permissions_update_returns_404(
    client,
    mock_db,
):
    admin = make_user("Admin", 1)
    mock_db.scalar.side_effect = [admin, None]

    response = client.patch(
        f"/api/v1/documents/{uuid4()}/permissions",
        headers=auth_headers(admin),
        json={"role_ids": [2]},
    )

    assert response.status_code == 404
    mock_db.execute.assert_not_called()


@pytest.mark.parametrize(
    "role_name,role_id",
    [
        ("Employee", 2),
        ("Viewer", 3),
    ],
)
def test_non_admin_cannot_update_document_permissions(
    client,
    mock_db,
    role_name,
    role_id,
):
    user = make_user(role_name, role_id)

    response = client.patch(
        f"/api/v1/documents/{uuid4()}/permissions",
        headers=auth_headers(user),
        json={"role_ids": [2, 3]},
    )

    assert response.status_code == 403
    mock_db.execute.assert_not_called()


def test_missing_token_cannot_update_document_permissions(client):
    response = client.patch(
        f"/api/v1/documents/{uuid4()}/permissions",
        json={"role_ids": [2, 3]},
    )

    assert response.status_code == 401


def test_admin_can_get_document_permissions(client, mock_db):
    admin = make_user("Admin", 1)
    document = make_document()

    mock_db.scalar.side_effect = [admin, document]
    mock_db.scalars.return_value.all.return_value = [2, 3]

    response = client.get(
        f"/api/v1/documents/{document.id}/permissions",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json() == {
        "document_id": str(document.id),
        "role_ids": [2, 3],
    }


def test_document_without_permissions_returns_empty_role_ids(
    client,
    mock_db,
):
    admin = make_user("Admin", 1)
    document = make_document()

    mock_db.scalar.side_effect = [admin, document]
    mock_db.scalars.return_value.all.return_value = []

    response = client.get(
        f"/api/v1/documents/{document.id}/permissions",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["role_ids"] == []


def test_missing_document_permissions_returns_404(client, mock_db):
    admin = make_user("Admin", 1)
    mock_db.scalar.side_effect = [admin, None]

    response = client.get(
        f"/api/v1/documents/{uuid4()}/permissions",
        headers=auth_headers(admin),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"


@pytest.mark.parametrize(
    "role_name,role_id",
    [
        ("Employee", 2),
        ("Viewer", 3),
    ],
)
def test_non_admin_cannot_get_document_permissions(
    client,
    mock_db,
    role_name,
    role_id,
):
    user = make_user(role_name, role_id)

    response = client.get(
        f"/api/v1/documents/{uuid4()}/permissions",
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_missing_token_cannot_get_document_permissions(client):
    response = client.get(
        f"/api/v1/documents/{uuid4()}/permissions"
    )

    assert response.status_code == 401
