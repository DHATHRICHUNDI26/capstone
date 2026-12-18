Enterprise AI Knowledge & Workflow Assistant
An AI-powered enterprise application for managing documents, retrieving knowledge with retrieval-augmented generation (RAG), assisting employees with support requests, and managing approval-based workflows.
Contents
- Overview
- Architecture
- Features
- Roles and access
- Technology stack
- Prerequisites
- Configuration
- Local development
- Database initialization
- Create the initial administrator
- Docker deployment
- API documentation
- Testing and validation
- Persistent data
- Troubleshooting
- Planned improvements
Overview
The Enterprise AI Knowledge & Workflow Assistant combines document management, role-based access control, AI-assisted knowledge retrieval, support assistance, and approval workflows in one application.

The backend exposes REST APIs through FastAPI. The frontend is a React single-page application. PostgreSQL stores application records, while ChromaDB stores vector data used for semantic retrieval. Google Gemini is used for embedding and answer-generation tasks.
Architecture
                         Browser
                            |
                            v
                  React + Vite frontend
                       localhost:5173
                            |
                            v
                  FastAPI REST backend
                       localhost:8001
                     /api/v1 endpoints
                      /      |      \
                     v       v       v
                PostgreSQL ChromaDB Gemini API
                              |
                              v
                         Document files

                  Optional Langfuse tracing
Main components
- Frontend: React, JavaScript/JSX, React Router, and Vite.
- Backend: FastAPI, SQLAlchemy, Pydantic Settings, and Uvicorn.
- Relational database: PostgreSQL.
- Vector database: ChromaDB.
- AI provider: Google Gemini through the google-genai SDK.
- Document processing: PDF extraction, chunking, and indexing services.
- Observability: Optional Langfuse client integration.
The Docker Compose deployment contains three services: db, backend, and frontend.
Features
- User authentication and JWT-based sessions.
- Role-based access control.
- User administration.
- Document upload and document management.
- Document-level permissions.
- Document extraction, chunking, and indexing.
- Semantic retrieval and RAG-based Knowledge Assistant.
- AI-assisted support workflows.
- Approval workflows.
- Admin dashboard.
- AI usage and audit-log data models and backend functionality.
- Document processing log records.
- Optional Langfuse observations and Gemini token-usage extraction.
The application enforces document-level permissions in the backend. Frontend visibility should not be treated as a substitute for backend authorization.
Roles and access
The application uses these roles:
Role	Intended access
Admin	Administrative functions, user management, and administrative views.
Employee	Employee-facing document, knowledge, and support workflows, subject to document permissions.
Viewer	Read-oriented access, subject to document permissions.


The exact actions available to a user are enforced by the backend's authorization rules and document-level permissions.
Technology stack
Area	Technology
Backend language	Python 3.11+
API	FastAPI
ORM and migrations	SQLAlchemy, Alembic
Database	PostgreSQL 16
Vector store	ChromaDB
AI SDK	Google GenAI (google-genai)
Embeddings	Gemini embedding model
Answer generation	Gemini generation model
Observability	Langfuse (optional configuration)
Frontend	React 19, JavaScript/JSX
Routing	React Router
Frontend tooling	Vite, ESLint
Containers	Docker, Docker Compose


Prerequisites
For local development:
- Python 3.11 or later.
- uv for Python dependency and environment management.
- Node.js 22 or later and npm.
- PostgreSQL 16 (or a compatible PostgreSQL version).
- A Google Gemini API key for AI-powered embedding and generation features.
For container deployment:
- Docker Engine or Docker Desktop.
- Docker Compose v2.
A Langfuse account and keys are optional. The application is designed to continue running when Langfuse credentials are not configured.
Configuration
Create backend/.env using the variable names below. Do not commit this file or share its secrets.
APP_NAME=Enterprise AI Knowledge and Workflow Assistant
APP_ENV=development
DEBUG=false

DB_HOST=localhost
DB_PORT=5432
DB_NAME=enterprise_ai
DB_USER=postgres
DB_PASSWORD=replace_with_a_strong_database_password

JWT_SECRET_KEY=replace_with_a_long_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

GEMINI_API_KEY=your_gemini_api_key
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_EMBEDDING_DIMENSIONS=768
GEMINI_GENERATION_MODEL=gemini-3.5-flash-lite

DOCUMENT_CHUNK_SIZE=1000
DOCUMENT_CHUNK_OVERLAP=200

CHROMA_COLLECTION_NAME=enterprise_documents
CHROMA_PERSIST_DIRECTORY=./chroma_db
FILE_STORAGE_PATH=./uploads

LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=
Notes:
- These names correspond to the settings defined in backend/app/core/config.py.
- Use a strong, unique JWT_SECRET_KEY and database password.
- Keep GEMINI_API_KEY private. AI functionality that calls Gemini requires a valid key.
- Langfuse is disabled if any of its three settings are missing.
- For Docker Compose, DB_NAME, DB_USER, and DB_PASSWORD are also used for PostgreSQL container initialization. The Compose file loads backend/.env for the backend and uses that file for Compose interpolation when started with --env-file.
- The Compose configuration overrides DB_HOST to db, CHROMA_PERSIST_DIRECTORY to /app/chroma_db, and FILE_STORAGE_PATH to /app/uploads inside the backend container.
Local development
The following commands are run from the project root unless stated otherwise.
1. Install backend dependencies
cd D:\capstone\backend
uv sync --all-groups
The development dependency group includes pytest, pytest-cov, and httpx.
2. Start PostgreSQL
Start a local PostgreSQL server and create the database and database user matching DB_NAME, DB_USER, and DB_PASSWORD in backend/.env.

Set DB_HOST=localhost for a locally running PostgreSQL instance.
3. Run database migrations
From D:\capstone\backend:
uv run alembic upgrade head
4. Start the backend
From D:\capstone\backend:
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
The backend is available at http://localhost:8001.
5. Install and start the frontend
Open another PowerShell terminal:
cd D:\capstone\frontend
npm ci
$env:VITE_API_BASE_URL = "http://localhost:8001/api/v1"
npm run dev
The Vite development server is normally available at http://localhost:5173.
Database initialization
Applying Alembic migrations creates the database schema. The initial role records must also exist before creating the first administrator.
Create the initial roles
After migrations have completed, run the following from D:\capstone\backend:
@'
from app.core.database import SessionLocal
from app.models import Role

db = SessionLocal()
try:
    for name in ["Admin", "Employee", "Viewer"]:
        role = db.query(Role).filter(Role.name == name).first()
        if role is None:
            db.add(Role(name=name))
            print(f"Created role: {name}")
        else:
            print(f"Role already exists: {name}")
    db.commit()
finally:
    db.close()
'@ | uv run python -
The script is safe to rerun: it checks whether each role already exists before inserting it.
Create the initial administrator
The project provides backend/create_initial_admin.py. It prompts for the administrator's full name, email, and password; checks that the email is not already registered and that the Admin role exists; hashes the password; and creates an active administrator account.
Local development
First ensure that the database migrations and initial roles have been created. Then, from D:\capstone\backend, run:
uv run python create_initial_admin.py
Follow the interactive prompts. The password is entered using a hidden password prompt.
Docker deployment
The current backend/Dockerfile copies the application and migrations but does not copy create_initial_admin.py into the image. For the current Docker setup, copy the script into the running backend container:
cd D:\capstone
docker cp backend\create_initial_admin.py capstone_backend:/app/create_initial_admin.py
docker compose --env-file backend/.env exec backend uv run python create_initial_admin.py
Run the role-creation step first, as described in the Docker deployment section below. The script must be present in the container before it can be executed.

Do not put administrator passwords in source control, scripts, Dockerfiles, or this README.
Docker deployment
Docker Compose starts three services:
Service	Image/build	Host port
db	postgres:16-alpine	5432
backend	backend/Dockerfile	8001
frontend	frontend/Dockerfile	5173


The Compose configuration includes health checks and waits for PostgreSQL to become healthy before starting the backend. The frontend waits for the backend health check.
1. Configure the environment
Create and populate backend/.env as described in Configuration. Ensure that DB_NAME, DB_USER, and DB_PASSWORD are set.
2. Build and start the services
From D:\capstone:
docker compose --env-file backend/.env up -d --build
3. Apply database migrations
docker compose --env-file backend/.env exec backend uv run alembic upgrade head
4. Create initial roles in the Docker database
Run this from D:\capstone:
@'
from app.core.database import SessionLocal
from app.models import Role

db = SessionLocal()
try:
    for name in ["Admin", "Employee", "Viewer"]:
        role = db.query(Role).filter(Role.name == name).first()
        if role is None:
            db.add(Role(name=name))
            print(f"Created role: {name}")
        else:
            print(f"Role already exists: {name}")
    db.commit()
finally:
    db.close()
'@ | docker compose --env-file backend/.env exec -T backend uv run python -
5. Create the initial administrator
Use the Docker-specific script-copy and execution commands in Create the initial administrator.
6. Check service status and logs
docker compose --env-file backend/.env ps
docker compose --env-file backend/.env logs backend
docker compose --env-file backend/.env logs frontend
docker compose --env-file backend/.env logs db
7. Open the application
- Frontend: http://localhost:5173
- Backend: http://localhost:8001
- API documentation: http://localhost:8001/docs
Stop the services
docker compose --env-file backend/.env down
This stops and removes the containers and network but preserves named volumes.

To remove the containers and all persisted database, ChromaDB, and uploaded-file data, use the destructive command below only when that data is no longer needed:
docker compose --env-file backend/.env down -v
API documentation
FastAPI provides interactive API documentation when the backend is running:
- Swagger UI: http://localhost:8001/docs
- ReDoc: http://localhost:8001/redoc
- OpenAPI JSON: http://localhost:8001/openapi.json
Application API routes are registered under /api/v1.

Use the live OpenAPI documentation as the authoritative reference for endpoint paths, request schemas, response schemas, and authorization requirements.
Testing and validation
Backend tests
From D:\capstone\backend:
uv run pytest
Run with coverage:
uv run pytest --cov=app
Frontend lint and production build
From D:\capstone\frontend:
npm ci
npm run lint
npm run build
Docker validation
From D:\capstone:
docker compose --env-file backend/.env config --quiet
docker compose --env-file backend/.env ps
The first command validates the resolved Compose configuration. The second displays container status.
Persistent data
Docker Compose declares three named volumes:
Volume	Purpose
postgres_data	PostgreSQL database files
chroma_data	ChromaDB persistent vector data
uploads_data	Uploaded document files


These volumes persist when containers are stopped or recreated. Back up important data before deleting volumes or performing database maintenance.
Troubleshooting
Backend cannot connect to PostgreSQL
- For local development, check that PostgreSQL is running and DB_HOST, DB_PORT, DB_NAME, DB_USER, and DB_PASSWORD match the local database.
- In Docker Compose, the backend must connect to the database service using DB_HOST=db.
- Check service health and logs with docker compose --env-file backend/.env ps and docker compose --env-file backend/.env logs db backend.
Database tables or roles are missing
Run Alembic migrations, then run the initial role-creation command. Migrations create the schema; the initial role records are a separate setup step.
Initial administrator creation reports that the Admin role does not exist
Create the Admin, Employee, and Viewer roles first, then rerun the administrator creation script.
Docker cannot find create_initial_admin.py
The current backend Dockerfile does not include that script in the image. Copy it into the running container using the docker cp command documented above.
Gemini requests fail
Check that GEMINI_API_KEY is set correctly and that the configured Gemini models are available to the API key and project. Avoid sharing the key in logs, screenshots, or support requests.
Langfuse tracing is disabled
The application disables Langfuse initialization unless LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, and LANGFUSE_HOST are all configured. Langfuse is optional and should not prevent normal application operation when unconfigured.
Planned improvements
The following are planned areas of continued development and should not be interpreted as completed features solely because related models or dependencies exist:
- Review and complete Admin Logs backend APIs, including audit, AI usage, and document-processing log access, filtering, pagination, and Admin-only authorization.
- Conduct an OWASP-focused security assessment covering authentication, authorization, SQL injection, prompt injection, document access, sensitive-data exposure, and approval workflow protections.
- Add CI/CD automation for backend tests, frontend lint/build, and security checks.
- Verify and extend Langfuse tracing coverage for RAG operations and Gemini calls, including latency, token usage, errors, and cost visibility.
- Implement the Admin Logs frontend after the backend log APIs have been verified.