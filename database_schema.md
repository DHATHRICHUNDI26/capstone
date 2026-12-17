Enterprise AI Knowledge & Workflow Assistant
PostgreSQL Database Schema --- Version 1.0
Status: Approved
Approval date: 2026-12-15
Database: PostgreSQL
ORM: SQLAlchemy 2.0
Migrations: Alembic

This document records the approved database design for the Enterprise AI
Knowledge & Workflow Assistant. It is the implementation baseline for
the nine PostgreSQL entities described below.
1. Database responsibilities
- PostgreSQL is the source of truth for relational and business
  data.
- ChromaDB stores document chunks and embeddings. Its index is
  rebuildable from the original documents and processing pipeline.
- Langfuse stores detailed AI traces.
- Original PDF and TXT files are stored in persistent, backend-managed
  file storage. PostgreSQL stores their metadata and storage path.
2. Entity overview
                        \# Table                         Responsibility

                         1 `roles`                       Predefined
                                                         application roles

                         2 `users`                       User accounts and
                                                         authentication

                         3 `documents`                   Uploaded document
                                                         metadata

                         4 `document_role_permissions`   Role-based document
                                                         access

                         5 `support_requests`            Approved IT support
                                                         requests

                         6 `approvals`                   AI-generated
                                                         proposals and human
                                                         decisions

                         7 `audit_logs`                  User and system/AI
                                                         activity records

                         8 `ai_usage_logs`               Summarized AI usage
                                                         metrics

                         9 `document_processing_logs`    Document processing
                                                         attempts and retries

3. Table definitions
3.1 roles
Stores the predefined application roles.
  Column            PostgreSQL type   Constraints       Description
  id              INTEGER         Primary key,      Role identifier
generated
identity          

  name            VARCHAR(50)     Unique, not null  Role name

  description     VARCHAR(255)    Nullable          Role description
created_at      TIMESTAMPTZ     Not null, default Creation time
NOW()
Seed the following roles:
ID Name

 1 Admin
 2 Employee
 3 Viewer
Role names should be treated consistently by the application. The
initial roles are predefined; role assignment and authorization are
enforced by the backend.
3.2 users
Stores user account and authentication information.
  Column            PostgreSQL type   Constraints       Description
  id              UUID            Primary key       User identifier

  full_name       VARCHAR(150)    Not null          Full name

  email           VARCHAR(255)    Unique, not null  Login email

  password_hash   VARCHAR(255)    Not null          Secure password
hash; never
plaintext

  role_id         INTEGER         FK → roles.id,  Assigned role
not null          

  is_active       BOOLEAN         Not null, default Account active
TRUE            flag

  last_login_at   TIMESTAMPTZ     Nullable          Last successful
login

  created_at      TIMESTAMPTZ     Not null          Creation time
updated_at      TIMESTAMPTZ     Not null          Last update time
Rules: - Email addresses must be unique. - Every user has exactly one
role. - Inactive users cannot authenticate. - Passwords are securely
hashed. - The backend verifies JWT authentication and role permissions
on protected endpoints.
3.3 documents
Stores metadata for uploaded PDF and TXT files.
  Column                PostgreSQL type   Constraints       Description
  id                  UUID            Primary key       Document
identifier

  title               VARCHAR(255)    Not null          Display title

  original_filename   VARCHAR(255)    Not null          Uploaded filename

  file_path           VARCHAR(500)    Not null          Backend-managed
storage path

  file_type           VARCHAR(20)     Not null; check   pdf or txt
constraint        

  file_size           BIGINT          Not null; greater Size in bytes
than zero         

  file_hash           VARCHAR(64)     Unique, not null  SHA-256 checksum

  uploaded_by         UUID            FK → users.id,  Uploading user
not null          

  processing_status   VARCHAR(20)     Not null; check   Processing
constraint        lifecycle state

  error_message       TEXT            Nullable          Safe processing
failure detail

  created_at          TIMESTAMPTZ     Not null          Upload time
updated_at          TIMESTAMPTZ     Not null          Last update time
Allowed values: - file_type: pdf, txt - processing_status:
pending, processing, completed, failed

Rules: - Validate file type and size before processing. - file_hash is
globally unique. The same file content cannot be uploaded twice,
regardless of uploader. - PostgreSQL stores metadata; ChromaDB stores
extracted chunks and embeddings. - Original files remain in persistent
backend-managed storage. - Failed documents can be reprocessed. Each
attempt is preserved in document_processing_logs. - Do not expose
internal storage paths to unauthorized users.
3.4 document_role_permissions
Implements role-based document access. This is a many-to-many junction
table between documents and roles.
  Column            PostgreSQL type   Constraints       Description
  id              UUID            Primary key       Permission
identifier

  document_id     UUID            FK →              Document
documents.id,
not null          

  role_id         INTEGER         FK → roles.id,  Role receiving
not null          access

  granted_by      UUID            FK → users.id,  User who granted
not null          access
created_at      TIMESTAMPTZ     Not null          Grant time
Constraint: - UNIQUE(document_id, role_id)

A document can be assigned to multiple roles, and a role can access
multiple documents. One row represents one document-role grant; do not
store multiple role IDs in one field.

Admin policy: Admin access is handled by an explicit backend
authorization policy, not by creating a permission row for every
document. All access checks, including RAG retrieval, must enforce the
same policy before document content is sent to Gemini.
3.5 support_requests
Stores IT support requests created after a proposal is approved.
  Column            PostgreSQL type   Constraints       Description
  id              UUID            Primary key       Support request
identifier

  title           VARCHAR(255)    Not null          Issue title

  description     TEXT            Not null          Issue details

  category        VARCHAR(50)     Not null          Issue category

  priority        VARCHAR(20)     Not null          Priority

  status          VARCHAR(30)     Not null; check   Request lifecycle
constraint        status

  created_by      UUID            FK → users.id,  Request creator
not null          

  created_at      TIMESTAMPTZ     Not null          Creation time
updated_at      TIMESTAMPTZ     Not null          Last update time
Allowed status values, exactly: - open - closed - resolved

Rules: - A support request is inserted only after the associated
proposal is approved. - Its initial status is open. - Approval states
are not stored in this table. - Backend logic controls permitted status
transitions.
### 3.6 `approvals`

Stores AI-generated support-request proposals and human decisions.

| Column | PostgreSQL type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary key | Approval/proposal identifier |
| `proposed_by` | UUID | FK → `users.id`, NOT NULL | Employee who submitted the proposal |
| `request_payload` | JSONB | NOT NULL | Validated proposed request details |
| `status` | VARCHAR(20) | NOT NULL, default `pending`; CHECK constraint | Approval decision status |
| `reviewed_by` | UUID | FK → `users.id`, nullable | Employee who reviewed the proposal |
| `decision_at` | TIMESTAMPTZ | Nullable | Decision time |
| `rejection_reason` | TEXT | Nullable | Mandatory reason when a proposal is rejected |
| `support_request_id` | UUID | FK → `support_requests.id`, UNIQUE, nullable | Request created after approval |
| `created_at` | TIMESTAMPTZ | NOT NULL | Proposal creation time |

**Allowed status values:**
- `pending`
- `approved`
- `rejected`

**Lifecycle rules:**

- A pending proposal has no reviewer, decision timestamp, rejection reason, or support request.
- An approved proposal records its reviewer and decision time, has no rejection reason, and links to exactly one created support request.
- A rejected proposal records its reviewer and decision time, requires a non-empty rejection reason, and has no support request.
- Under the approved workflow, the proposing employee reviews their own proposal; backend authorization must enforce this.
- A proposal can be decided only once. Concurrent approval attempts must be handled safely.
- Approval decision, support-request creation, linking, and success audit event occur in one PostgreSQL transaction.
- Rejection updates the approval and records its audit event in one transaction; it does not create a support request.

**Rejection reason rules:**

| Status | `rejection_reason` |
|---|---|
| `pending` | NULL |
| `approved` | NULL |
| `rejected` | NOT NULL and non-empty |

The unique nullable `support_request_id` prevents one support request from being linked to multiple approval records.

Application-level transaction logic must ensure that an approved proposal has one linked request and a pending or rejected proposal has none. Use database constraints where possible.
3.7 audit_logs
Stores important user-generated and system/AI-generated activity.
  Column            PostgreSQL type   Constraints       Description
  id              UUID            Primary key       Audit record
identifier

  user_id         UUID            FK → users.id,  User responsible;
nullable          null for
system-originated
event

  action          VARCHAR(100)    Not null          Action name

  entity_type     VARCHAR(50)     Not null          Affected entity
type

  entity_id       UUID            Nullable          Affected record
identifier

  details         JSONB           Nullable          Safe
action-specific
metadata

  ip_address      VARCHAR(45)     Nullable          Request IP address
created_at      TIMESTAMPTZ     Not null          Event time
Example actions: - document_uploaded - document_deleted -
support_request_proposed - approval_approved - approval_rejected -
support_request_created - support_request_resolved -
user_role_updated

Rules: - Audit records are append-only for normal application
operations. - Normal users cannot modify or delete audit records. - Only
authorized administrators can view audit records. - user_id may be
null for system/AI-originated events; details identifies the
operation. - Do not log passwords, JWTs, API keys, secrets, sensitive
document content, or unnecessary personal data. - Successful critical
operations write their audit event in the same PostgreSQL transaction. -
Failed attempts that must be recorded after a transaction rollback are
written separately and clearly identified as failed attempts. -
entity_id is polymorphic because it can refer to different entity
tables; it is not a conventional foreign key.
3.8 ai_usage_logs
Stores summarized AI usage metrics for administrative reporting.
Detailed traces remain in Langfuse.
  Column             PostgreSQL type   Constraints       Description
  id               UUID            Primary key       Usage record
identifier

  user_id          UUID            FK → users.id,  User who
nullable          initiated the
operation

  model_name       VARCHAR(100)    Not null          Model used

  operation        VARCHAR(50)     Not null          Operation type

  input_tokens     INTEGER         Not null, default Input token count
0; non-negative 

  output_tokens    INTEGER         Not null, default Output token
0; non-negative count

  latency_ms       INTEGER         Not null;         Operation
non-negative      duration

  estimated_cost   NUMERIC(12,6)   Not null, default Estimated cost
0; non-negative 

  status           VARCHAR(20)     Not null; check   Operation result
constraint        
created_at       TIMESTAMPTZ     Not null          Event time
Examples of operation: - rag - embedding - function_calling

Allowed status values: - success - failure

Rules: - Record failed operations as well as successful operations. -
Avoid storing prompts or outputs containing sensitive information. -
Cost is an estimate and depends on the applicable model pricing and
token accounting. - Langfuse remains the source for detailed AI traces;
PostgreSQL supports summarized dashboard queries.
3.9 document_processing_logs
Stores each document processing attempt, including retries.
  Column             PostgreSQL type   Constraints       Description
  id               UUID            Primary key       Processing log
identifier

  document_id      UUID            FK →              Document
documents.id,   processed
not null          

  attempt_number   INTEGER         Not null, greater Attempt sequence
than zero         

  status           VARCHAR(20)     Not null; check   Attempt status
constraint        

  error_message    TEXT            Nullable          Safe failure
detail

  started_at       TIMESTAMPTZ     Not null          Attempt start
time

  completed_at     TIMESTAMPTZ     Nullable          Attempt
completion time
created_at       TIMESTAMPTZ     Not null          Log creation time
Allowed status values: - processing - completed - failed

Constraint: - UNIQUE(document_id, attempt_number)

Rules: - Each attempt gets a new row. - Retrying never overwrites
earlier attempt history. - A failed attempt retains safe error
details. - A completed attempt records its completion time. - Processing
state in documents is updated consistently with the current attempt.
4. Relationship mapping
  Parent table            Child table                   Relationship
  roles                 users                       One-to-many

  roles                 document_role_permissions   One-to-many

  documents             document_role_permissions   One-to-many

  users                 documents                   One-to-many

  users                 support_requests            One-to-many

  users                 approvals (proposed_by)   One-to-many

  users                 approvals (reviewed_by)   One-to-many

  support_requests      approvals (via              One request can be
support_request_id)         linked to at most one
approval; an approval
may have no request
until approved

  users                 audit_logs                  One-to-many, optional
user reference

  users                 ai_usage_logs               One-to-many, optional
user reference
documents             document_processing_logs    One-to-many
Relationship notes
- document_role_permissions is the junction table for the
  many-to-many document/role relationship.
- The nullable, unique approvals.support_request_id allows pending
  and rejected proposals to have no request.
- audit_logs.entity_id is polymorphic and intentionally has no
  single-table foreign key.
- User references in audit_logs and ai_usage_logs are nullable to
  support system-originated events.
5. Constraints
5.1 Unique constraints
  Table                         Column(s)               Purpose
  roles                       name                  Prevent duplicate role
names

  users                       email                 Prevent duplicate
accounts

  documents                   file_hash             Global duplicate-file
detection

  document_role_permissions   document_id,          Prevent duplicate role
role_id               grants

  approvals                   support_request_id    Prevent linking one
request to multiple
approvals
document_processing_logs    document_id,          Prevent duplicate
attempt_number        attempt numbers
5.2 Check constraints
  Table                        Column                  Allowed values or
condition
  documents                  file_type             pdf, txt

  documents                  processing_status     pending,
processing,
completed, failed

  documents                  file_size             Greater than zero

  support_requests           status                open, closed,
resolved

  approvals                  status                pending, approved,
rejected

  ai_usage_logs              status                success, failure

  ai_usage_logs              token counts, latency,  Non-negative
estimated cost          

  document_processing_logs   status                processing,
completed, failed
document_processing_logs   attempt_number        Greater than zero
Approval state consistency should also be enforced: - Pending:
reviewed_by, decision_at, and support_request_id are null. -
Approved: reviewed_by, decision_at, and support_request_id are not
null. - Rejected: reviewed_by and decision_at are not null;
support_request_id is null. - The approved self-review workflow
requires reviewed_by = proposed_by.

Use SQL CHECK constraints for same-row conditions where practical and
transactional application logic for conditions involving other rows or
authorization.
6.indexes
  Table                         Index columns                Reason
  users                       role_id                    Filter users by role

  documents                   uploaded_by                Find documents by
uploader

  documents                   processing_status          Find pending/failed
documents

  document_role_permissions   role_id                    Find documents
available to a role

  support_requests            created_by                 Find a user's requests

  support_requests            status                     Filter request
lifecycle

  approvals                   proposed_by                Find a user's proposals

  approvals                   status                     Find pending/reviewed
proposals

  audit_logs                  created_at                 Time-based audit
queries

  audit_logs                  (entity_type, entity_id)   Find events for an
entity

  ai_usage_logs               created_at                 Time-based usage
reports

  ai_usage_logs               user_id                    Usage by user
document_processing_logs    document_id                Processing history by
document
PostgreSQL automatically creates indexes for primary keys and unique
constraints. Avoid adding duplicate indexes for those same columns.
7. Transaction and consistency rules
7.1 Approve a proposal
Perform the following operations in one PostgreSQL transaction:
1. Load and lock the proposal row.
2. Verify that it is pending and the authenticated employee is
   authorized to decide it.
3. Update the approval to approved, recording reviewer and decision
   time.
4. Create the support request with open status.
5. Link the new request through support_request_id.
6. Insert the success audit event.
7. Commit.
If any database operation fails, roll back the entire transaction. Use
row locking or an equivalent concurrency-safe conditional update so two
concurrent approval attempts cannot create duplicate requests.
7.2 Reject a proposal
In one PostgreSQL transaction:
1. Lock and verify the pending proposal.
2. Set status to rejected.
3. Record reviewer and decision time.
4. Insert the rejection audit event.
5. Commit.
No support request is created.
7.3 Process a document
PostgreSQL and ChromaDB do not share a normal PostgreSQL transaction.
Use processing states and recovery:
1. Store document metadata and an initial processing log.
2. Mark the document as processing.
3. Extract text, chunk it, and generate embeddings.
4. Index the chunks in ChromaDB.
5. After successful indexing, mark the document completed and close
   the attempt log.
6. On failure, record failed status and safe error details.
7. Reprocessing creates a new attempt and must replace or reconcile
   prior vectors safely.
PostgreSQL remains authoritative for document metadata and processing
state. ChromaDB is a rebuildable vector index.
7.4 Audit behavior
- Write success audit records in the same transaction as critical
  business changes.
- If a transaction rolls back, do not leave a success event for the
  rolled-back operation.
- If failed attempts must be audited, record them separately after
  rollback with an explicit failure outcome.
- Prevent ordinary application users from updating or deleting audit
  records.
8. Database authorization rules
- FastAPI validates JWTs and enforces role-based permissions.
- Admin can manage users/roles, access administrative functions, and
  view authorized audit and operational information.
- Employee can use permitted document and support-workflow operations.
- Viewer has read-only access to authorized knowledge resources.
- Document access is granted through document_role_permissions;
  Admin receives access through an explicit backend policy.
- Authorization must be checked before document chunks are included in
  a Gemini prompt.
- Frontend route visibility is not a security boundary; backend
  authorization is mandatory.
9. Storage and observability boundaries
  Data                                            Storage
  User accounts and roles                         PostgreSQL
Document metadata and file path                 PostgreSQL
Original PDF/TXT files                          Persistent backend-managed storage
Document chunks and embeddings                  ChromaDB
Support requests and approval decisions         PostgreSQL
Audit records                                   PostgreSQL
Summarized AI token, latency and cost metrics   PostgreSQL
Detailed AI traces                              Langfuse
Document processing attempt history             PostgreSQL
10. Approval record
The following design decisions have been approved:
- Nine PostgreSQL entities.
- Role-based document access through document_role_permissions.
- Global SHA-256 duplicate-file restriction through unique
  documents.file_hash.
- Support-request statuses limited to open, closed, and
  resolved.
- Approval statuses limited to pending, approved, and rejected.
- A support request is created only after approval and starts as
  open.
- Approval and request creation are atomic.
- User and system/AI actions are audited.
- AI usage summaries are stored in PostgreSQL; detailed traces are
  stored in Langfuse.
- Document processing attempts are retained across retries.
- PostgreSQL is authoritative; ChromaDB is a recoverable vector index.
Schema status: APPROVED --- implementation baseline.

No application code or migrations are created by this document.
Implementation should follow the approved spec.md and plan.md, with
SQLAlchemy 2.0 mode