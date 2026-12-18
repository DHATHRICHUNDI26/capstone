FROM python:3.11-slim
# Set application working directory
WORKDIR /app
# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
# Configure uv
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV PATH="/app/.venv/bin:$PATH"
# Copy dependency definitions
COPY backend/pyproject.toml backend/uv.lock ./
# Install production dependencies
RUN uv sync --frozen --no-dev
# Copy backend application
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini ./alembic.ini
# Create persistent storage directories
RUN mkdir -p /app/chroma_db /app/uploads
# Expose FastAPI port
EXPOSE 8001
# Start FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
