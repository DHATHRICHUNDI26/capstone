# Enterprise AI Knowledge & Workflow Assistant
## API Design – Version 1.0

**Status:** Draft for Review  
**API Style:** REST  
**Backend:** FastAPI  
**Base URL:** `/api/v1/`  
**Authentication:** JWT Bearer Token  
**Database:** PostgreSQL  

---

## 1. API Design Principles

- RESTful endpoint conventions.
- JSON request and response bodies, except file uploads.
- JWT authentication for protected endpoints.
- Backend-enforced role-based access control.
- Pydantic request and response validation.
- Consistent HTTP status codes.
- PostgreSQL as the source of truth for business data.
- Document authorization before RAG retrieval and AI prompt construction.

## 2. Authentication API

### 2.1 Login

`POST /api/v1/auth/login`

**Access:** Public

Request:
```json
{
  "email": "employee@example.com",
  "password": "password"
}
```

Response: `200 OK`

Returns:
- Access token
- Token type (`bearer`)
- User profile (ID, full name, email, role)

Backend responsibilities:
- Find user by email.
- Verify password hash.
- Check account status.
- Generate JWT.
- Update `last_login_at`.

### 2.2 Get Current User

`GET /api/v1/auth/me`

**Access:** Authenticated users

Returns the authenticated user's ID, name, email, role and active status.

JWT configuration:

| Setting | Value |
|---|---|
| Token | JWT access token |
| Algorithm | HS256 |
| Expiration | 30 minutes |
| Transport | Authorization Bearer |
| Frontend storage | In-memory |
| Refresh token | Not included initially |

## 3. Users API

**Access:** Admin only for all user-management endpoints.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/users` | List users with pagination |
| POST | `/users` | Create user |
| GET | `/users/{user_id}` | Get user details |
| PATCH | `/users/{user_id}/role` | Change user role |
| PATCH | `/users/{user_id}/status` | Activate/deactivate user |

### Important rules
- Admin creates accounts by providing name, email, password and role.
- Backend hashes passwords before storage.
- Email must be unique.
- Password hashes must never appear in API responses.
- Role changes must reference an existing role.
- Only Admin can manage users.

## 4. Documents API

### 4.1 Upload Document

`POST /documents`

**Access:** Admin, Employee

Content type: `multipart/form-data`

Accept PDF and TXT files.

Backend responsibilities:
- Validate file type and size.
- Calculate SHA-256 file hash.
- Reject duplicate content.
- Store original file in persistent storage.
- Record document metadata.
- Set `uploaded_by` from the authenticated user.
- Create processing log.
- Start document processing.

Response: `201 Created`

Returns document metadata and initial processing status.

### 4.2 List Documents

`GET /documents`

**Access:** Admin, Employee, Viewer

Returns paginated documents according to access permissions.

### 4.3 Get Document Details

`GET /documents/{document_id}`

**Access:** Admin or permitted role.

### 4.4 Get Document Processing Status

`GET /documents/{document_id}/status`

**Access:** Admin or permitted role.

### 4.5 Update Document Permissions

`PATCH /documents/{document_id}/permissions`

**Access:** Admin only.

Request:
```json
{
  "role_ids": [2, 3]
}
```

Backend responsibilities:
- Validate document existence.
- Validate role IDs.
- Update document-role permissions.
- Set `granted_by` from the authenticated Admin.

### Document authorization rules

| Role | Upload | View documents | Manage permissions |
|---|---|---|---|
| Admin | Yes | All | Yes |
| Employee | Yes | Assigned documents | No |
| Viewer | No | Assigned documents | No |

Important:
- `uploaded_by` identifies the uploader.
- `role_id` in `document_role_permissions` identifies the role granted access.
- Employee uploads do not automatically grant document permissions.
- Admin must assign permissions separately.
- Until permissions are assigned, only Admin can access the uploaded document.
- Unauthorized document chunks must never enter the Gemini prompt.

## 5. RAG API

### Ask a Question

`POST /rag/query`

**Access:** Admin, Employee, Viewer

Request:
```json
{
  "question": "What is the company leave policy?"
}
```

Response:
```json
{
  "query_id": "query-uuid",
  "question": "What is the company leave policy?",
  "answer": "Answer generated using authorized documents.",
  "sources": [
    {
      "document_id": "document-uuid",
      "filename": "leave_policy.pdf",
      "page_number": 2,
      "relevance_score": 0.91
    }
  ],
  "created_at": "2026-12-15T10:30:00Z"
}
```

Backend responsibilities:
1. Authenticate user.
2. Identify user role.
3. Retrieve only accessible documents.
4. Generate query embedding.
5. Search ChromaDB.
6. Enforce document permissions before using retrieved chunks.
7. Generate an answer using Gemini.
8. Return answer and source references.

**Conversation handling:** Each question is independent. No conversation history or message storage is included initially.

## 6. Workflows API

### Create Support Request Proposal

`POST /workflows/support-requests`

**Access:** Employee only.

Request:
```json
{
  "title": "Laptop not working",
  "description": "My laptop does not start.",
  "category": "Technical",
  "priority": "High"
}
```

Backend responsibilities:
- Validate proposal.
- Create an `approvals` record with pending status.
- Record proposing employee.
- Create an audit event.
- Do not create a support request yet.

Response: `201 Created`

Returns approval ID, pending status, proposer and creation timestamp.

**Attachments:** Not supported initially.

## 7. Approvals API

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/approvals` | Admin, Employee | List approvals |
| GET | `/approvals/{approval_id}` | Admin, proposing Employee | View approval |
| POST | `/approvals/{approval_id}/approve` | Proposing Employee | Approve proposal |
| POST | `/approvals/{approval_id}/reject` | Proposing Employee | Reject proposal |

### Listing rules
- Admin can view all approvals.
- Employee can view only their own proposals.
- Pagination and status filtering are supported.

### Approve proposal

`POST /approvals/{approval_id}/approve`

On approval:
1. Lock and validate the pending approval.
2. Verify the authenticated Employee is the proposer.
3. Update approval status to approved.
4. Record reviewer and decision timestamp.
5. Create a support request with status `open`.
6. Link the support request to the approval.
7. Record audit event.
8. Commit all database changes in one transaction.

### Reject proposal

`POST /approvals/{approval_id}/reject`

Request:
```json
{
  "reason": "The issue has already been resolved."
}
```

Rules:
- Rejection reason is mandatory.
- Store reason in `approvals.rejection_reason`.
- Set status to rejected.
- Record reviewer and decision timestamp.
- Create audit event.
- Do not create a support request.

### Concurrency and consistency
- Only pending approvals can be decided.
- Concurrent decisions must not produce duplicate support requests.
- Use row locking or equivalent concurrency-safe updates.
- Failed transactions must roll back all related changes.

## 8. Audit API

### List Audit Logs

`GET /audit`

**Access:** Admin only.

Supported query parameters:

| Parameter | Purpose |
|---|---|
| `page` | Page number |
| `page_size` | Records per page |
| `user_id` | Filter by user |
| `action` | Filter by action |
| `entity_type` | Filter by entity |
| `start_date` | Start date |
| `end_date` | End date |

Rules:
- Return newest records first.
- Support pagination and filtering.
- Read-only endpoint.
- No update or delete operations.
- No CSV export initially.
- Never expose passwords, tokens, API keys or sensitive document content.

## 9. Admin API

### 9.1 Dashboard

`GET /admin/dashboard`

**Access:** Admin only.

Returns four metrics:

```json
{
  "total_users": 25,
  "active_users": 22,
  "total_documents": 40,
  "pending_approvals": 3
}
```

Uses simple PostgreSQL count queries.

No complex reporting or analytics initially.

### 9.2 Health Check

`GET /admin/health`

**Access:** Admin only.

Checks:
- FastAPI application availability.
- PostgreSQL connectivity.
- ChromaDB connectivity.

Gemini and Langfuse health monitoring are excluded initially.

## 10. Common Error Responses

| HTTP Status | Meaning |
|---|---|
| 400 | Bad request |
| 401 | Authentication required or invalid |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 409 | Conflict, such as duplicate email/file or an already-decided approval |
| 413 | Uploaded file too large |
| 415 | Unsupported file type |
| 422 | Request validation failure |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 502 | External AI service error |
| 503 | Required service unavailable |

Error responses should use a consistent structure and must not expose internal stack traces or secrets.

## 11. Security Rules

1. Protected endpoints require JWT authentication.
2. Backend enforces role-based authorization.
3. Frontend route restrictions are not a security boundary.
4. Passwords are securely hashed.
5. Sensitive information must not be logged.
6. Document permissions must be enforced during RAG retrieval.
7. User-supplied uploader and permission-grantor identities are never trusted.
8. Audit records are protected from ordinary update and delete operations.
9. File uploads must be validated before processing.

## 12. API Inventory

| Module | Endpoints |
|---|---:|
| Auth | 2 |
| Users | 5 |
| Documents | 5 |
| RAG | 1 |
| Workflows | 1 |
| Approvals | 4 |
| Audit | 1 |
| Admin | 2 |
| **Total** | **21** |

## 13. Implementation Scope Boundaries

The following are intentionally excluded from the initial implementation:

- Refresh tokens.
- Multi-turn conversation history.
- Document attachments in support proposals.
- CSV audit export.
- Complex dashboard analytics.
- Gemini and Langfuse health monitoring.
- Additional public AI endpoints.
- Unapproved workflow features.

The implementation must follow the approved specification, plan and database design, including the approved `rejection_reason` addition to the `approvals` table.

---

**Document status: DRAFT — awaiting user review and approval.**