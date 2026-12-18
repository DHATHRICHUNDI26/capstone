import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import engine
from app.core.dependencies import require_roles
from app.models.user import User
from app.services.vector_store import vector_store

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)
@router.get("/health")
def get_application_health(
    current_user: User = Depends(require_roles("Admin")),
):
    checks = {
        "application": "healthy",
        "postgresql": "healthy",
        "chromadb": "healthy",
    }
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("PostgreSQL health check failed.")
        checks["postgresql"] = "unhealthy"
    try:
        vector_store.client.heartbeat()
    except Exception:
        logger.exception("ChromaDB health check failed.")
        checks["chromadb"] = "unhealthy"
    all_healthy = all(
        check == "healthy"
        for check in checks.values()
    )
    response = {
        "status": "healthy" if all_healthy else "unhealthy",
        "checks": checks,
    }
    return JSONResponse(
        status_code=200 if all_healthy else 503,
        content=response,
    )
