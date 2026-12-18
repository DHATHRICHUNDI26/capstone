from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exception_handlers import (
    http_exception_handler,
    unexpected_exception_handler,
    validation_exception_handler,
)

exception_app = FastAPI()
exception_app.add_exception_handler(HTTPException, http_exception_handler)
exception_app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler,
)
exception_app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)
exception_app.add_exception_handler(Exception, unexpected_exception_handler)
class ErrorTestPayload(BaseModel):
    name: str
@exception_app.get("/http-error")
def raise_http_error():
    raise HTTPException(status_code=403, detail="Access denied")
@exception_app.post("/validation-error")
def validate_payload(payload: ErrorTestPayload):
    return payload
@exception_app.get("/unexpected-error")
def raise_unexpected_error():
    raise RuntimeError("Sensitive internal database details")
def test_http_exception_response():
    client = TestClient(exception_app)
    response = client.get("/http-error")
    assert response.status_code == 403
    assert response.json() == {"detail": "Access denied"}
def test_validation_exception_response():
    client = TestClient(exception_app)
    response = client.post("/validation-error", json={})
    assert response.status_code == 422
    assert "detail" in response.json()
    assert response.json()["detail"][0]["loc"] == ["body", "name"]
def test_unexpected_exception_response():
    client = TestClient(exception_app, raise_server_exceptions=False)
    response = client.get("/unexpected-error")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "Sensitive internal database details" not in response.text
def test_unmatched_route_returns_404():
    client = TestClient(exception_app)
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


