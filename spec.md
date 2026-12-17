# Enterprise AI Knowledge & Workflow Assistant
## Software Requirements Specification (SRS)

| Document Information | Details |
|---|---|
| Project Name | Enterprise AI Knowledge & Workflow Assistant |
| Document Type | Software Requirements Specification |
| Version | 1.0 |
| Status | Draft – Pending Final Review |
| Backend | Python + FastAPI |
| Frontend | React + TypeScript + Vite |
| Relational Database | PostgreSQL |
| Vector Database | ChromaDB |
| LLM | Gemini 3.5 Lite |
| AI Observability | Langfuse |
| Deployment | Docker Compose |

---

# 1. Introduction

## 1.1 Purpose

The purpose of this project is to develop an Enterprise AI Knowledge & Workflow Assistant that enables employees to retrieve organizational information from uploaded documents and perform predefined IT support workflows through an AI-powered conversational interface.

The application combines Retrieval-Augmented Generation (RAG), AI function calling, role-based access control, and human approval mechanisms to provide a secure and controlled enterprise AI solution.

The system will provide two primary capabilities:

1. **Knowledge Assistance:** Employees can ask natural-language questions and receive context-grounded answers with document citations.
2. **Workflow Assistance:** Employees can describe IT-related issues, receive structured support-request proposals, and submit them through a mandatory human approval process.

## 1.2 Problem Statement

Organizations maintain important information across documents, policies, technical guides, and internal knowledge resources.

Employees may find it difficult to locate relevant information quickly. Additionally, routine IT support activities often require manual interaction and repetitive steps.

A conventional chatbot may generate unsupported answers or execute actions without appropriate authorization.

This project addresses these challenges through:

- Document-based semantic search.
- Retrieval-Augmented Generation.
- Grounded AI responses with citations.
- Structured AI outputs.
- Predefined AI-powered workflow tools.
- Mandatory human approval.
- Role-based authorization.
- AI evaluation and observability.

## 1.3 Objectives

The primary objectives are:

- Develop a secure full-stack enterprise application.
- Implement document ingestion and semantic retrieval.
- Generate grounded answers using Gemini.
- Implement AI-powered IT support workflows.
- Enforce human approval before workflow execution.
- Implement role-based access control.
- Evaluate retrieval, answer quality, and agent behavior.
- Monitor AI performance, latency, token usage, and failures.
- Provide reproducible deployment using Docker Compose.

---

# 2. Project Scope

## 2.1 In Scope

The application will include:

- User authentication and authorization.
- Three user roles: Admin, Employee, and Viewer.
- PDF and TXT document uploads.
- Document text extraction and chunking.
- Gemini-based embedding generation.
- ChromaDB vector storage.
- Semantic document retrieval.
- RAG-based question answering.
- Grounded responses with citations.
- Pydantic-based structured response validation.
- Gemini Function Calling.
- IT support-request creation proposals.
- Mandatory human approval and rejection.
- Support-request status retrieval.
- Workflow audit trails.
- Administrative dashboard.
- AI evaluation.
- Security and guardrails.
- Langfuse observability.
- Automated testing.
- Docker Compose deployment.
- GitHub Actions CI.

## 2.2 Out of Scope

The following are not part of the current implementation:

- Microservices architecture.
- MCP server or MCP client.
- Autonomous execution of IT support actions.
- Direct database access by Gemini.
- Unrestricted AI-generated tool execution.
- Integration with external enterprise ticketing platforms.
- Distributed task queues.
- Real-time communication using WebSockets.
- Multi-cloud deployment.

---

# 3. User Roles and Authorization

The application will use Role-Based Access Control (RBAC).

Three roles are defined.

## 3.1 Admin

The Admin has administrative privileges.

Responsibilities:

- Manage users and roles.
- Upload and manage documents.
- View document processing information.
- Access the knowledge assistant.
- Create and review support-request proposals.
- Approve or reject their own proposals.
- View support-request information.
- Access administrative dashboards.
- View AI activity and operational metrics.
- Access authorized audit records.

## 3.2 Employee

The Employee uses the application for organizational knowledge retrieval and IT support workflows.

Responsibilities:

- Access authorized knowledge resources.
- Ask questions through the knowledge assistant.
- Upload documents.
- View document processing status.
- Create support-request proposals.
- Approve or reject their own proposals.
- Track their support requests.

## 3.3 Viewer

The Viewer has read-only access.

Responsibilities:

- View approved knowledge resources.
- Ask questions about authorized documents.
- Access permitted read-only information.

Restrictions:

- Cannot upload documents.
- Cannot create support requests.
- Cannot approve or reject workflows.
- Cannot manage users or roles.
- Cannot access administrative functions.

## 3.4 Role Permission Matrix

| Feature | Admin | Employee | Viewer |
|---|:---:|:---:|:---:|
| Login | Yes | Yes | Yes |
| Knowledge assistant | Yes | Yes | Yes |
| Ask questions | Yes | Yes | Yes |
| Upload documents | Yes | Yes | No |
| View document processing status | Yes | Yes | No |
| Create support proposals | Yes | Yes | No |
| Approve/reject own proposals | Yes | Yes | No |
| Track support requests | Yes | Yes | No |
| Manage users | Yes | No | No |
| Manage roles | Yes | No | No |
| Administrative dashboard | Yes | No | No |
| View all audit records | Yes | No | No |

Document-level permissions will additionally restrict which documents users can retrieve.

All authorization decisions must be enforced by the backend. Frontend visibility restrictions alone are not considered security controls.

---

# 4. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React |
| Frontend Language | TypeScript |
| Frontend Build Tool | Vite |
| Backend | Python |
| Backend Framework | FastAPI |
| API Architecture | REST |
| API Validation | Pydantic |
| Authentication | JWT |
| Password Security | Secure password hashing |
| Relational Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Database Migrations | Alembic |
| Vector Database | ChromaDB |
| LLM | Gemini 3.5 Lite |
| Embeddings | Gemini embedding model |
| AI Function Calling | Gemini Function Calling |
| AI Observability | Langfuse |
| Backend Testing | Pytest |
| Frontend E2E Testing | Playwright |
| Linting and Formatting | Ruff |
| Security Scanning | Bandit |
| Dependency Scanning | pip-audit |
| CI/CD | GitHub Actions |
| Containerization | Docker |
| Orchestration | Docker Compose |
| Version Control | Git |

---

# 5. System Architecture

## 5.1 Architectural Pattern

The application will follow a **Modular Monolith Architecture**.

The backend will run as a single FastAPI application, internally divided into independent functional modules.

Each module will have clearly defined responsibilities and communicate through application services.

This approach provides separation of concerns without introducing the operational complexity of microservices.

## 5.2 Architecture Layers

### Layer 1: Presentation Layer

Technology: React + TypeScript + Vite.

Responsibilities:

- Authentication interface.
- Role-aware navigation.
- Employee dashboard.
- Document management interface.
- Knowledge assistant interface.
- Support assistant interface.
- Approval interface.
- Support-request history.
- Administrative dashboard.

### Layer 2: API Layer

Technology: FastAPI.

Responsibilities:

- REST API endpoints.
- JWT authentication.
- Authorization enforcement.
- Request validation.
- Response serialization.
- API exception handling.

All API endpoints will use the `/api/v1/` prefix.

### Layer 3: Application Layer

Contains the business logic and functional modules.

| Module | Responsibility |
|---|---|
| Auth | Authentication, JWT and password hashing |
| Users | User management and role administration |
| Documents | Upload, extraction, processing and metadata |
| RAG | Semantic retrieval and question answering |
| AI | Gemini integration, prompts and structured outputs |
| Workflows | Support-request operations and function calling |
| Approvals | Approval and rejection processes |
| Audit | Workflow and administrative audit records |
| Admin | Administrative dashboards and health information |
| Observability | Langfuse integration and AI tracing |

### Layer 4: AI Integration Layer

Technology: Google GenAI SDK.

Responsibilities:

- Gemini text generation.
- Embedding generation.
- Function calling.
- Structured response generation.
- Controlled retries and timeout handling.
- AI response validation.

All Gemini interactions must pass through the centralized AI module.

### Layer 5: Data Layer

**PostgreSQL**

Stores:

- Users.
- Roles.
- Document metadata.
- Support requests.
- Approval records.
- Audit records.
- Workflow execution information.

PostgreSQL is the authoritative source of business data.

**ChromaDB**

Stores:

- Document chunks.
- Chunk embeddings.
- Document identifiers.
- Retrieval metadata.

ChromaDB is used for semantic search and can be rebuilt from successfully processed source documents.

**Document Storage**

Original PDF and TXT files will be stored in a backend-managed directory mounted as a persistent Docker volume.

**Langfuse**

Stores AI observability information, including traces, latency, token usage, estimated costs, and failures.

## 5.3 Role-Based Service Architecture

All three roles use the same frontend application and backend application.

The available features depend on the authenticated user's role.

The backend independently verifies permissions before allowing access to protected operations.

The application will not create separate backend applications for different roles.

## 5.4 System Communication

The frontend communicates with FastAPI using REST APIs over HTTP/HTTPS.

Communication formats:

- JSON for normal API requests and responses.
- Multipart/form-data for document uploads.

FastAPI communicates with:

- PostgreSQL for relational data.
- ChromaDB for vector operations.
- Gemini for AI generation and embeddings.
- Langfuse for AI observability.
- Persistent document storage for original files.

## 5.5 Database Consistency

PostgreSQL remains the source of truth.

The application will not attempt distributed transactions between PostgreSQL and ChromaDB.

Instead:

1. PostgreSQL records document metadata and processing status.
2. ChromaDB stores document chunks and embeddings.
3. A document is marked completed only after successful indexing.
4. Failures are recorded in PostgreSQL.
5. Failed processing can be retried through controlled reprocessing.
6. Deletion operations must track incomplete cleanup across both databases.

---

# 6. Functional Requirements

## FR-01: Authentication and Authorization

- FR-01.1: Users must be able to log in using valid credentials.
- FR-01.2: Passwords must be securely hashed.
- FR-01.3: Authentication must use JWT.
- FR-01.4: JWT expiration must be enforced.
- FR-01.5: The system must support Admin, Employee, and Viewer roles.
- FR-01.6: The backend must enforce role-based permissions.
- FR-01.7: Unauthorized requests must be rejected.
- FR-01.8: Protected resources must enforce document-level access permissions.

## FR-02: Document Management

- FR-02.1: Authorized users must be able to upload PDF and TXT documents.
- FR-02.2: Uploaded files must undergo file type and size validation.
- FR-02.3: The system must extract text from uploaded documents.
- FR-02.4: Extracted text must be divided into manageable chunks.
- FR-02.5: The system must generate embeddings using Gemini.
- FR-02.6: Document chunks and embeddings must be stored in ChromaDB.
- FR-02.7: Document metadata must be stored in PostgreSQL.
- FR-02.8: The system must handle duplicate documents.
- FR-02.9: Document processing status must be tracked.
- FR-02.10: Authorized users must be able to view processing status.
- FR-02.11: Document access permissions must be enforced.

## FR-03: RAG Knowledge Assistant

- FR-03.1: Users must be able to ask natural-language questions.
- FR-03.2: The system must generate embeddings for user queries.
- FR-03.3: Relevant document chunks must be retrieved using ChromaDB.
- FR-03.4: Retrieval must respect document-level permissions.
- FR-03.5: Gemini must generate answers using retrieved context.
- FR-03.6: Answers must include relevant document citations.
- FR-03.7: The system must avoid unsupported answers.
- FR-03.8: The system must provide an insufficient-context response when relevant information is unavailable.
- FR-03.9: Retrieved document content must be treated as untrusted input.
- FR-03.10: Retrieval performance must be evaluated.

## FR-04: Structured AI Responses

- FR-04.1: AI responses must follow a predefined response schema.
- FR-04.2: Pydantic must validate generated structured outputs.
- FR-04.3: Responses must include answer, sources, confidence, and status.
- FR-04.4: Supported statuses must include:
  - `success`
  - `insufficient_context`
  - `fallback`
  - `error`
- FR-04.5: Invalid AI responses must be handled safely.
- FR-04.6: The system must not generate fabricated citations.
- FR-04.7: Confidence must be based on available evidence.

## FR-05: AI Workflow Assistant

- FR-05.1: Users must be able to describe IT-related issues using natural language.
- FR-05.2: Gemini Function Calling must identify appropriate predefined tools.
- FR-05.3: The supported tools must include:
  - `create_support_request`
  - `get_support_request_status`
- FR-05.4: Tool arguments must be validated by the backend.
- FR-05.5: The system must generate a structured support-request proposal.
- FR-05.6: Human approval must be mandatory before support-request creation.
- FR-05.7: Users must be able to approve or reject their own proposals.
- FR-05.8: Rejected requests must not execute.
- FR-05.9: Approved requests must be persisted in PostgreSQL.
- FR-05.10: Duplicate execution must be prevented.
- FR-05.11: Users must be able to retrieve support-request status.
- FR-05.12: Workflow operations must be audited.

**Security restrictions:**

- Gemini must not access PostgreSQL directly.
- Only predefined backend functions may execute.
- The backend must independently verify approval status.
- AI-generated arguments must never be trusted without validation.

## FR-06: Administration Dashboard

Authorized administrators must be able to:

- FR-06.1: View users.
- FR-06.2: Manage user roles.
- FR-06.3: View uploaded documents.
- FR-06.4: View document processing information.
- FR-06.5: View AI and support-request activity.
- FR-06.6: View application health.
- FR-06.7: Monitor latency, token usage, and estimated costs.
- FR-06.8: View errors and failed requests.

## FR-07: Error Handling

The application must handle:

- FR-07.1: Invalid user input.
- FR-07.2: Unsupported, corrupted, or empty documents.
- FR-07.3: Document extraction failures.
- FR-07.4: Embedding generation failures.
- FR-07.5: Gemini API failures and timeouts.
- FR-07.6: Invalid structured AI responses.
- FR-07.7: PostgreSQL failures.
- FR-07.8: ChromaDB failures.
- FR-07.9: Unauthorized requests.
- FR-07.10: Invalid workflow arguments.
- FR-07.11: Workflow execution failures.
- FR-07.12: Duplicate execution attempts.

The system must provide consistent API error responses, controlled retries, and safe logging.

## FR-08: AI Evaluation

The system must support evaluation of three AI capabilities.

**Retrieval evaluation:**

- Hit@3.
- Mean Reciprocal Rank (MRR).
- Retrieval relevance.

**Answer evaluation:**

- Answer correctness.
- Faithfulness to retrieved context.
- Citation correctness.
- Appropriate insufficient-context fallback.

**Agent evaluation:**

- Intent identification.
- Tool selection.
- Parameter validation.
- Approval enforcement.
- Execution and rejection handling.

Evaluation datasets and defined thresholds must be maintained.

Deterministic tests must be preferred in routine CI execution to minimize unnecessary Gemini API calls.

## FR-09: Security and Guardrails

- FR-09.1: Validate user input.
- FR-09.2: Protect against prompt injection.
- FR-09.3: Treat uploaded document content as untrusted.
- FR-09.4: Prevent unauthorized document retrieval.
- FR-09.5: Prevent unauthorized workflow execution.
- FR-09.6: Enforce mandatory human approval.
- FR-09.7: Protect sensitive information.
- FR-09.8: Include security tests for prompt injection and approval bypass attempts.
- FR-09.9: Perform static security and dependency vulnerability scans.

## FR-10: AI Observability

- FR-10.1: Record AI traces.
- FR-10.2: Monitor LLM latency.
- FR-10.3: Track token usage.
- FR-10.4: Estimate AI usage costs.
- FR-10.5: Track AI failures.
- FR-10.6: Record workflow tool execution traces.
- FR-10.7: Integrate Langfuse.
- FR-10.8: Display relevant operational metrics in the Admin Dashboard.

## FR-11: Workflow Audit Trail

- FR-11.1: Record proposed support requests.
- FR-11.2: Record approval and rejection decisions.
- FR-11.3: Record the identity of the approving or rejecting user.
- FR-11.4: Record workflow tool execution attempts and outcomes.
- FR-11.5: Associate audit records with unique identifiers.
- FR-11.6: Protect approval and audit records against unauthorized access.
- FR-11.7: Restrict audit record access to authorized administrators.

---

# 7. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Performance | Target average RAG response time below 3 seconds under a defined local test workload. |
| NFR-02 | Reliability | The application must handle LLM and database failures gracefully without crashing. |
| NFR-03 | Security | The application must implement secure password hashing, JWT authentication, RBAC, and protected API endpoints. |
| NFR-04 | AI Safety | The application must protect against prompt injection, treat uploaded documents as untrusted, and provide grounded answers with valid citations. |
| NFR-05 | Scalability | The modular backend must support future extension. |
| NFR-06 | Maintainability | API endpoints, business logic, database operations, and AI services must be separated. |
| NFR-07 | Validation | Pydantic must validate API requests, responses, and structured AI outputs. |
| NFR-08 | Deployment | The application must support reproducible Docker Compose deployment. |
| NFR-09 | Observability | Langfuse must support AI tracing, token usage, estimated costs, latency, and failure monitoring. |
| NFR-10 | Testing | The application must include automated unit, integration, security, and Playwright E2E tests. |

The performance target will be validated under a documented local test workload. External Gemini API latency and free-tier availability are dependencies that may affect observed performance.

---

# 8. Document Processing Architecture

Document processing will use FastAPI BackgroundTasks.

Processing sequence:

1. User uploads a document.
2. FastAPI validates its type and size.
3. Original file is stored in persistent document storage.
4. PostgreSQL records metadata and sets status to `processing`.
5. A background task extracts text.
6. Extracted text is divided into chunks.
7. Gemini generates embeddings.
8. Chunks and embeddings are stored in ChromaDB.
9. PostgreSQL status is updated to `completed` or `failed`.

BackgroundTasks are process-local and do not provide durable job execution. Failed or interrupted processing must be recoverable through controlled reprocessing.

---

# 9. RAG Query Architecture

The RAG request lifecycle:

1. User submits a question through React.
2. FastAPI validates the JWT.
3. Authorization checks determine which documents the user can access.
4. Gemini generates a query embedding.
5. ChromaDB retrieves relevant chunks.
6. Backend authorization ensures only permitted chunks are used.
7. Gemini generates an answer using authorized retrieved context.
8. Pydantic validates the structured response.
9. FastAPI returns the answer, citations, confidence, and status.
10. Langfuse records the AI trace and relevant performance information.

Unauthorized document content must never be passed to Gemini.

---

# 10. AI Workflow Architecture

The workflow request lifecycle:

1. Employee describes an IT issue.
2. FastAPI sends the request and predefined function declarations to Gemini.
3. Gemini identifies the appropriate function and generates structured arguments.
4. Backend validates the function and arguments.
5. A pending approval proposal is stored in PostgreSQL.
6. The employee reviews the proposal.
7. The employee approves or rejects it.
8. Approval triggers backend execution after independent authorization and approval checks.
9. Rejection prevents execution.
10. The outcome is recorded in the audit trail.

Duplicate execution must be prevented through backend-controlled execution state and appropriate transaction handling.

---

# 11. Backend API Organization

All APIs will use the `/api/v1/` prefix.

| Module | Example Endpoints |
|---|---|
| Authentication | `/auth/login`, `/auth/me` |
| Users | `/users`, `/users/{id}/role` |
| Documents | `/documents`, `/documents/{id}/status` |
| RAG | `/rag/query` |
| Workflows | `/workflows/support-requests` |
| Approvals | `/approvals/{id}/approve`, `/approvals/{id}/reject` |
| Audit | `/audit` |
| Administration | `/admin/dashboard`, `/admin/health` |

These are proposed endpoint names. Detailed request and response contracts will be established during API design.

FastAPI OpenAPI documentation will describe the API contracts.

---

# 12. Error Handling and Recovery

The application will use centralized FastAPI exception handlers.

| Failure | Expected Behavior |
|---|---|
| Invalid JWT | HTTP 401 |
| Insufficient permissions | HTTP 403 |
| Invalid request | HTTP 400 or 422, as appropriate |
| Gemini unavailable | Controlled fallback response |
| Invalid Gemini output | Reject invalid output safely |
| Embedding failure | Mark document processing as failed |
| ChromaDB unavailable | Return controlled retrieval error |
| PostgreSQL unavailable | Return controlled database error |
| Workflow failure | Record failure and prevent duplicate execution |

Additional principles:

- Controlled retries for transient failures.
- No unlimited retry loops.
- Consistent error-response schemas.
- No sensitive information in API error messages.
- Important failures must be recorded for observability.

---

# 13. Evaluation Strategy

## 13.1 Retrieval Evaluation

Dataset:

Approximately 20 manually verified questions.

Metrics:

- Hit@3.
- MRR.
- Retrieval relevance.

Proposed acceptance thresholds:

| Metric | Target |
|---|---:|
| Hit@3 | ≥ 85% |
| MRR | ≥ 0.75 |
| Retrieval Relevance | ≥ 80% |

Expected relevant document chunks must be identified for each evaluation question.

## 13.2 Answer Evaluation

Evaluation dimensions:

- Correctness.
- Faithfulness to retrieved context.
- Citation correctness.
- Appropriate fallback when information is unavailable.

Assessment will combine manual evaluation and deterministic validation.

## 13.3 Agent Evaluation

Dataset:

Approximately 10 manually verified IT workflow scenarios.

Evaluation dimensions:

- Intent identification.
- Correct tool selection.
- Structured parameter generation.
- Parameter validation.
- Approval enforcement.
- Successful execution.
- Rejection handling.
- Duplicate execution prevention.
- Status retrieval.

Gemini-based evaluation will be used selectively. Deterministic tests will verify backend authorization, validation, approval, and execution behavior.

## 13.4 CI Evaluation

Routine CI must prioritize deterministic tests.

Gemini API calls should be minimized to conserve free-tier quota.

Evaluation datasets and thresholds must be maintained as project artifacts.

---

# 14. Risk Assessment

| ID | Risk | Mitigation |
|---|---|---|
| R-01 | LLM hallucination | Ground answers in retrieved context, citations, faithfulness evaluation, and fallback responses. |
| R-02 | Prompt injection | Input validation, untrusted context separation, guardrails, and security tests. |
| R-03 | Unauthorized document access | RBAC, document-level access checks, and authorization during retrieval. |
| R-04 | Invalid LLM output | Pydantic validation, controlled retries, and fallback handling. |
| R-05 | Gemini API failure | Timeouts, limited retries, exception handling, and graceful fallback. |
| R-06 | Excessive API usage or quota exhaustion | Caching, controlled API calls, usage monitoring, and minimized embedding/generation requests. |
| R-07 | Unauthorized workflow execution | Mandatory approval, backend verification, argument validation, and duplicate execution prevention. |
| R-08 | Database failure | Health checks, transaction handling, and controlled errors. |
| R-09 | Dependency vulnerabilities | Bandit, pip-audit, and vulnerability remediation. |
| R-10 | PostgreSQL–ChromaDB inconsistency | Processing states, partial-failure handling, and controlled reprocessing. |

---

# 15. Security Architecture

Security must be enforced at the backend.

## 15.1 Authentication

- Secure password hashing.
- JWT-based authentication.
- Token expiration validation.
- Protected API endpoints.

## 15.2 Authorization

- Role-based permissions.
- Document-level authorization.
- Backend verification of workflow permissions.
- Restricted administrative operations.

## 15.3 AI Security

- Uploaded documents treated as untrusted.
- Prompt injection protection.
- Structured output validation.
- Predefined backend tools only.
- Mandatory human approval.
- No direct database access for Gemini.

## 15.4 Data Security

- Parameterized database operations.
- Environment-based secrets.
- Restricted database access.
- No secrets committed to Git.
- Sensitive information excluded from application logs.

## 15.5 Security Validation

- Bandit static analysis.
- pip-audit dependency scanning.
- Prompt injection tests.
- Unauthorized access tests.
- Approval bypass tests.
- Workflow duplicate-execution tests.

---

# 16. Observability Architecture

Langfuse will be used for AI observability.

The system must monitor:

- Gemini traces.
- LLM latency.
- Token usage.
- Estimated costs.
- AI failures.
- Workflow tool execution traces.

Python logging will capture application-level events.

FastAPI health endpoints will expose application and dependency health information.

The Admin Dashboard will display relevant operational metrics.

Sensitive information such as passwords, JWTs, API keys, and unnecessary document content must not be logged.

Observability failures must not crash the main application.

---

# 17. Testing Architecture

| Test Type | Tool | Purpose |
|---|---|---|
| Unit Testing | Pytest | Validate individual functions and services. |
| Integration Testing | Pytest | Validate interactions between modules and databases. |
| API Testing | FastAPI TestClient | Validate REST endpoints and authorization. |
| Frontend E2E | Playwright | Validate complete user workflows. |
| Security Testing | Pytest + Bandit | Validate access restrictions and security controls. |
| Dependency Scanning | pip-audit | Identify vulnerable dependencies. |
| AI Evaluation | Custom scripts | Evaluate retrieval, answer quality, and agent behavior. |

## 17.1 CI Pipeline

GitHub Actions will execute:

1. Ruff linting and formatting checks.
2. Bandit security scanning.
3. pip-audit dependency scanning.
4. Backend automated tests.
5. Frontend build.
6. Playwright E2E tests.
7. Deterministic evaluation checks.

External Gemini calls will not be required for every routine CI run.

---

# 18. Deployment Architecture

Docker Compose will manage the following services:

| Service | Responsibility |
|---|---|
| Frontend | React application |
| Backend | FastAPI application |
| PostgreSQL | Relational database |
| ChromaDB | Vector database |
| Langfuse | AI observability |

Additional requirements:

- Environment-based configuration.
- Secrets excluded from source control.
- Persistent volumes for database data.
- Persistent volume for original uploaded documents.
- Health checks for critical services.
- Reproducible deployment configuration.

---

# 19. Database Responsibilities

## 19.1 PostgreSQL

PostgreSQL will store:

- User records.
- Role information.
- Document metadata.
- Support requests.
- Approval decisions.
- Audit records.
- Workflow execution information.

SQLAlchemy 2.0 will handle ORM operations.

Alembic will manage database migrations.

## 19.2 ChromaDB

ChromaDB will store:

- Extracted document chunks.
- Embeddings.
- Document identifiers.
- Retrieval metadata.

## 19.3 Original Document Storage

Original PDF and TXT files will be stored in a backend-managed directory mounted as a persistent Docker volume.

PostgreSQL will maintain their metadata and storage paths.

---

# 20. User Stories and Acceptance Criteria

The following 46 user stories form the approved requirements baseline.

## FR-01: Authentication and Authorization

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-01 | As a user, I want to log in securely. | Valid credentials authenticate; invalid credentials are rejected. |
| US-02 | As a user, I want authenticated API access. | Valid JWT is accepted; invalid or expired JWT is rejected. |
| US-03 | As an Admin, I want to manage user roles. | Authorized Admin can assign supported roles. |
| US-04 | As a system, I want to enforce permissions. | Unauthorized operations are rejected by the backend. |

## FR-02: Document Management

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-05 | As an authorized user, I want to upload documents. | Supported PDF and TXT files are accepted. |
| US-06 | As a user, I want uploaded documents processed automatically. | Text extraction, chunking, embedding, and indexing occur. |
| US-07 | As a user, I want to see document processing status. | Processing status is available. |
| US-08 | As an Admin, I want to view uploaded documents. | Authorized administrative access is provided. |
| US-09 | As a system, I want to handle invalid and duplicate documents. | Invalid files are rejected and duplicates are handled consistently. |

## FR-03: RAG Knowledge Assistant

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-10 | As a user, I want to ask natural-language questions. | Questions are accepted and processed. |
| US-11 | As a user, I want grounded answers. | Answers are based on retrieved authorized context. |
| US-12 | As a user, I want answer citations. | Citations identify supporting documents and page references where available. |
| US-13 | As a user, I want an insufficient-context response. | Unsupported questions receive an appropriate fallback. |
| US-14 | As a developer, I want to evaluate retrieval. | Retrieval metrics are calculated against a verified dataset. |

## FR-04: Structured AI Responses

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-15 | As a developer, I want structured AI responses. | AI output follows a predefined schema. |
| US-16 | As a user, I want consistent response information. | Answer, sources, confidence, and status are returned. |
| US-17 | As a system, I want to handle invalid AI output. | Invalid output is rejected or handled through controlled fallback. |

## FR-05: AI Workflow Assistant

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-18 | As an Employee, I want to describe an IT issue. | The system identifies the intended support workflow. |
| US-19 | As an Employee, I want a structured support proposal. | The proposal contains validated information. |
| US-20 | As an Employee, I want to approve or reject proposals. | Only approved proposals can execute. |
| US-21 | As an Employee, I want to retrieve request status. | The system returns the appropriate support-request status. |
| US-22 | As an Admin, I want workflow audit information. | Proposals, decisions, and execution outcomes are recorded. |

## FR-06: Administration Dashboard

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-23 | As an Admin, I want to view users. | User information is displayed. |
| US-24 | As an Admin, I want to manage roles. | Authorized role changes are supported. |
| US-25 | As an Admin, I want to view documents. | Document metadata and status are available. |
| US-26 | As an Admin, I want to view AI and support activity. | Relevant activity information is displayed. |
| US-27 | As an Admin, I want operational metrics. | Relevant latency, usage, and cost information is available. |
| US-28 | As an Admin, I want application health information. | Health information is displayed. |

## FR-07: Error Handling

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-29 | As a user, I want understandable errors. | Errors use consistent and safe responses. |
| US-30 | As a system, I want graceful service failure handling. | External and database failures do not crash the application. |
| US-31 | As an Admin, I want failure information. | Relevant failures are recorded and observable. |

## FR-08: AI Evaluation

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-32 | As a developer, I want retrieval evaluation. | Hit@3, MRR, and relevance are measured. |
| US-33 | As a developer, I want answer evaluation. | Correctness, faithfulness, and citation correctness are assessed. |
| US-34 | As a developer, I want agent evaluation. | Intent, tool selection, validation, and approval are assessed. |
| US-35 | As a developer, I want evaluation thresholds in CI. | Deterministic evaluation checks run in CI. |

## FR-09: Security and Guardrails

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-36 | As a system, I want to enforce resource permissions. | Unauthorized resource access is blocked. |
| US-37 | As a system, I want to protect against untrusted documents. | Document content cannot override system instructions. |
| US-38 | As a system, I want approval enforcement. | Workflow actions cannot bypass mandatory approval. |
| US-39 | As a developer, I want security scans. | Security and dependency scanning are integrated. |

## FR-10: AI Observability

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-40 | As an Admin, I want AI traces. | AI interactions are traceable through Langfuse. |
| US-41 | As an Admin, I want AI usage metrics. | Latency and token usage are tracked. |
| US-42 | As an Admin, I want failure and cost monitoring. | Estimated costs and failures are observable. |

## FR-11: Workflow Audit Trail

| ID | User Story | Acceptance Criteria |
|---|---|---|
| US-43 | As an Admin, I want proposed requests recorded. | Workflow proposals are auditable. |
| US-44 | As an Admin, I want approval decisions recorded. | Approval and rejection identities and outcomes are stored. |
| US-45 | As an Admin, I want execution attempts recorded. | Tool attempts and execution outcomes are stored. |
| US-46 | As a system, I want protected audit records. | Unauthorized access to audit records is prevented. |

---

# 21. Definition of Done

A feature is considered complete when:

1. Its approved acceptance criteria are implemented.
2. Request and response validation are implemented.
3. Required authentication and authorization controls are enforced.
4. Appropriate automated tests are written and passing.
5. Failure scenarios are handled.
6. Relevant documentation is updated.
7. Changes are committed to Git.

Project completion additionally requires:

- All agreed functional requirements implemented.
- NFR validation completed.
- AI evaluation results documented.
- Security scans completed.
- Docker Compose deployment validated.
- README completed.
- Model Card completed.
- Prompt Card completed.
- `AI_USAGE_LOG.md` completed.
- Known limitations documented.
- Final testing and secret/PII checks completed.

---

# 22. Documentation Deliverables

The project documentation will include:

| Document | Purpose |
|---|---|
| `README.md` | Project overview, setup, architecture, execution, and usage |
| `spec.md` | Approved software requirements specification |
| `architecture.md` | Detailed architecture and design decisions |
| `model_card.md` | Model information, capabilities, limitations, and usage |
| `prompt_card.md` | Prompt design and guardrail documentation |
| `AI_USAGE_LOG.md` | AI-assisted development activities and human contributions |

The README must also document known limitations and distinguish AI-generated contributions from human implementation and verification.

---

# 23. Known Limitations

The following limitations must be considered during implementation:

1. Gemini API availability and free-tier quotas may affect AI operations.
2. LLM response latency depends partly on external API performance.
3. FastAPI BackgroundTasks do not provide durable job execution.
4. PostgreSQL and ChromaDB do not share distributed transactions.
5. AI-generated answers may still contain errors despite grounding and validation.
6. Evaluation results depend on the quality and coverage of manually verified datasets.
7. Local Docker Compose deployment does not automatically provide production-grade high availability.

---

# 24. Internship Objective Traceability

The project must demonstrate the following internship objectives.

## Objective 1: Full-Stack AI Application

Evidence:

- Approved specification and architecture.
- FastAPI backend.
- React frontend.
- Authentication and role management.
- PostgreSQL persistence.
- AI-powered functionality.
- Automated testing.
- Docker deployment.
- CI pipeline.
- Logging and metrics.
- Security scanning.
- README documentation.

## Objective 2: Enterprise AI Capabilities

Evidence:

- Problem specification and success metrics.
- RAG implementation with citations.
- AI function calling and human approval.
- Structured AI outputs.
- Error handling and guardrails.
- Retrieval, answer, and agent evaluation.
- Prompt injection security tests.
- Langfuse observability.
- Cost and latency monitoring.
- Docker reliability controls.
- Model Card and Prompt Card.

## Objective 3: Project Completion and Validation

Evidence:

- Completion of three internship checkpoint actions.
- Final README.
- Final automated testing.
- Final deployment validation.
- Removal of secrets and PII.
- Final project documentation.

The three checkpoint actions must be recorded individually using their original internship descriptions.

---

# 25. Acceptance Baseline

This specification consolidates the functional requirements, non-functional requirements, approved user stories, evaluation strategy, risk assessment, and architecture decisions reviewed during project planning.

The requirements and architecture are intended to form the implementation baseline.

**Document status: Draft – Pending Final Review.**

Implementation must not begin until the user explicitly approves this final specification.