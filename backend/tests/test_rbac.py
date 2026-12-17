import pytest
from fastapi import HTTPException

from app.core.dependencies import require_roles


@pytest.mark.parametrize(
    "user_role, allowed_roles, expected_status",
    [
        ("Admin", ("Admin",), "allowed"),
        ("Employee", ("Admin",), "denied"),
        ("Viewer", ("Admin",), "denied"),
        ("Admin", ("Admin", "Employee"), "allowed"),
        ("Employee", ("Admin", "Employee"), "allowed"),
        ("Viewer", ("Admin", "Employee"), "denied"),
        ("Viewer", ("Admin", "Employee", "Viewer"), "allowed"),
    ],
)
def test_role_authorization(
    test_user,
    user_role,
    allowed_roles,
    expected_status,
):
    test_user.role.name = user_role

    role_checker = require_roles(*allowed_roles)

    if expected_status == "allowed":
        result = role_checker(current_user=test_user)
        assert result is test_user

    else:
        with pytest.raises(HTTPException) as exc_info:
            role_checker(current_user=test_user)

        assert exc_info.value.status_code == 403
        assert exc_info.value.detail == (
            "You do not have permission to perform this action"
        )