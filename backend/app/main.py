from contextlib import asynccontextmanager
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.rate_limiter import limiter
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exceptions import RequestValidationError
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.rag import router as rag_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints import workflows, approvals
from app.core.logging_config import configure_logging
from app.core.config import settings
from app.core.observability import flush_langfuse
from app.api.v1.endpoints import health
from app.api.v1.endpoints import admin

from app.core.exception_handlers import (
    http_exception_handler,
    validation_exception_handler,
    unexpected_exception_handler,
)
configure_logging()
@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        yield
    finally:
        flush_langfuse()

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler,
)
app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)
app.add_exception_handler(
    Exception,
    unexpected_exception_handler,
)
# API v1 routes
app.include_router(auth_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(rag_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(workflows.router, prefix="/api/v1")
app.include_router(approvals.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")