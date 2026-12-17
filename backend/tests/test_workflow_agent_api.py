from unittest.mock import patch
from fastapi import HTTPException
from app.core.dependencies import get_current_user
def test_agent_requires_authentication(client):
    response = client.post(
        "/api/v1/workflows/agent",
        json={"message": "Hello"},
    )
    assert response.status_code == 401
def test_agent_successful_response(client, test_user):
    client.app.dependency_overrides[get_current_user] = (
        lambda: test_user
    )
    with patch(
        "app.api.v1.endpoints.workflows.run_workflow_agent",
        return_value="Your proposal is pending approval.",
    ) as mock_agent:
        response = client.post(
            "/api/v1/workflows/agent",
            json={"message": "Create a support request"},
        )
    assert response.status_code == 200
    assert response.json() == {
        "answer": "Your proposal is pending approval."
    }
    mock_agent.assert_called_once()
def test_agent_passes_authenticated_user(client, test_user):
    client.app.dependency_overrides[get_current_user] = (
        lambda: test_user
    )
    with patch(
        "app.api.v1.endpoints.workflows.run_workflow_agent",
        return_value="Completed.",
    ) as mock_agent:
        response = client.post(
            "/api/v1/workflows/agent",
            json={"message": "Check my request"},
        )
    assert response.status_code == 200
    kwargs = mock_agent.call_args.kwargs
    assert kwargs["current_user"] is test_user
    assert kwargs["message"] == "Check my request"
def test_agent_rejects_empty_message(client, test_user):
    client.app.dependency_overrides[get_current_user] = (
        lambda: test_user
    )
    response = client.post(
        "/api/v1/workflows/agent",
        json={"message": ""},
    )
    assert response.status_code == 422
def test_agent_handles_gemini_failure(client, test_user):
    client.app.dependency_overrides[get_current_user] = (
        lambda: test_user
    )
    with patch(
        "app.api.v1.endpoints.workflows.run_workflow_agent",
        side_effect=RuntimeError("Internal Gemini error"),
    ):
        response = client.post(
            "/api/v1/workflows/agent",
            json={"message": "Create a support request"},
        )
    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Workflow assistant could not process the request."
    )
