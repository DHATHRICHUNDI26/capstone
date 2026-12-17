
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy import delete, exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.document import Document
from app.models.document_processing_log import DocumentProcessingLog
from app.models.document_role_permissions import DocumentRolePermission
from app.models.role import Role
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentListItem,
    DocumentListResponse,
    DocumentProcessingStatusResponse,
    DocumentUploadResponse,
    DocumentPermissionUpdateRequest,
    DocumentPermissionUpdateResponse,
    DocumentPermissionResponse,
)
from app.services.document_processing import process_document
from app.services.document_storage import save_document_file
from app.services.document_validation import validate_document_content

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


@router.post(
    "",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("Admin", "Employee")),
):
    file_path = None

    try:
        # Validate filename
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename is required",
            )

        original_filename = (
            file.filename.replace("\\", "/").split("/")[-1]
        )

        extension = Path(original_filename).suffix.lower()

        # Validate extension
        if extension not in {".pdf", ".txt"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF and TXT files are allowed",
            )

        # Save file and calculate SHA-256 hash
        file_path, file_hash, file_size = save_document_file(
            file.file,
            extension,
        )

        # Validate actual file content
        with open(file_path, "rb") as saved_file:
            validate_document_content(saved_file, extension)

        # Check for duplicate content
        existing_document = db.scalar(
            select(Document).where(Document.file_hash == file_hash)
        )

        if existing_document is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A document with identical content already exists",
            )

        # Create document metadata
        now = datetime.now(timezone.utc)

        document = Document(
            title=Path(original_filename).stem[:255],
            original_filename=original_filename[:255],
            file_path=file_path,
            file_type=extension.lstrip("."),
            file_size=file_size,
            file_hash=file_hash,
            uploaded_by=current_user.id,
            processing_status="pending",
            error_message=None,
            created_at=now,
            updated_at=now,
        )

        # Persist document metadata
        db.add(document)
        db.commit()
        db.refresh(document)

        # Schedule document processing after successful commit
        background_tasks.add_task(
            process_document,
            str(document.id),
        )

        return document

    except HTTPException:
        db.rollback()

        if file_path is not None:
            Path(file_path).unlink(missing_ok=True)

        raise

    except IntegrityError:
        db.rollback()

        if file_path is not None:
            Path(file_path).unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A document with identical content already exists",
        )

    except ValueError as exc:
        db.rollback()

        if file_path is not None:
            Path(file_path).unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    except Exception:
        db.rollback()

        if file_path is not None:
            Path(file_path).unlink(missing_ok=True)

        raise

    finally:
        file.file.close()


@router.get(
    "",
    response_model=DocumentListResponse,
    status_code=status.HTTP_200_OK,
)
def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Admins can see all documents.
    # Other roles can see only documents assigned to their role.
    statement = select(Document)

    if current_user.role.name != "Admin":
        permission_exists = exists().where(
            DocumentRolePermission.document_id == Document.id,
            DocumentRolePermission.role_id == current_user.role_id,
        )

        statement = statement.where(permission_exists)

    # Count documents visible to the current user.
    total = db.scalar(
        select(func.count()).select_from(
            statement.subquery()
        )
    ) or 0

    total_pages = (total + page_size - 1) // page_size

    # Retrieve the requested page.
    documents = db.scalars(
        statement
        .order_by(Document.created_at.desc(), Document.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        DocumentListItem(
            id=document.id,
            title=document.title,
            original_filename=document.original_filename,
            file_type=document.file_type,
            file_size=document.file_size,
            uploaded_by=document.uploaded_by,
            processing_status=document.processing_status,
            created_at=document.created_at,
        )
        for document in documents
    ]

    return DocumentListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentDetailResponse,
    status_code=status.HTTP_200_OK,
)
def get_document_details(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Retrieve document
    document = db.scalar(
        select(Document).where(Document.id == document_id)
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Admins can access all documents.
    # Other roles must have explicit document permission.
    if current_user.role.name != "Admin":
        permission = db.scalar(
            select(DocumentRolePermission.id).where(
                DocumentRolePermission.document_id == document_id,
                DocumentRolePermission.role_id == current_user.role_id,
            )
        )

        if permission is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this document",
            )

    return document


@router.get(
    "/{document_id}/status",
    response_model=DocumentProcessingStatusResponse,
    status_code=status.HTTP_200_OK,
)
def get_document_processing_status(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Retrieve document
    document = db.scalar(
        select(Document).where(Document.id == document_id)
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Admins can access all documents.
    if current_user.role.name != "Admin":

        # Check whether the user's role has permission.
        permission = db.scalar(
            select(DocumentRolePermission.id).where(
                DocumentRolePermission.document_id == document_id,
                DocumentRolePermission.role_id == current_user.role_id,
            )
        )

        if permission is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this document",
            )

    # Retrieve the latest processing attempt.
    latest_attempt = db.scalar(
        select(DocumentProcessingLog)
        .where(
            DocumentProcessingLog.document_id == document_id
        )
        .order_by(
            DocumentProcessingLog.attempt_number.desc()
        )
        .limit(1)
    )

    return DocumentProcessingStatusResponse(
        document_id=document.id,
        processing_status=document.processing_status,
        error_message=document.error_message,
        latest_attempt=latest_attempt,
    )


@router.get(
    "/{document_id}/permissions",
    response_model=DocumentPermissionResponse,
    status_code=status.HTTP_200_OK,
)
def get_document_permissions(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("Admin")),
):
    # Verify document exists.
    document = db.scalar(
        select(Document).where(Document.id == document_id)
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Retrieve currently assigned role IDs.
    role_ids = db.scalars(
        select(DocumentRolePermission.role_id)
        .where(
            DocumentRolePermission.document_id == document_id
        )
        .order_by(DocumentRolePermission.role_id)
    ).all()

    return DocumentPermissionResponse(
        document_id=document_id,
        role_ids=role_ids,
    )


@router.patch(
    "/{document_id}/permissions",
    response_model=DocumentPermissionUpdateResponse,
    status_code=status.HTTP_200_OK,
)
def update_document_permissions(
    document_id: UUID,
    payload: DocumentPermissionUpdateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("Admin")),
):
    # Verify document exists.
    document = db.scalar(
        select(Document).where(Document.id == document_id)
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Reject duplicate role IDs.
    if len(payload.role_ids) != len(set(payload.role_ids)):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Duplicate role IDs are not allowed",
        )

    # Validate all supplied role IDs.
    if payload.role_ids:
        existing_role_ids = set(
            db.scalars(
                select(Role.id).where(Role.id.in_(payload.role_ids))
            ).all()
        )

        invalid_role_ids = set(payload.role_ids) - existing_role_ids

        if invalid_role_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid role IDs: {sorted(invalid_role_ids)}",
            )

    try:
        # Remove all existing permissions for this document.
        db.execute(
            delete(DocumentRolePermission).where(
                DocumentRolePermission.document_id == document_id
            )
        )

        # Grant the requested permissions.
        for role_id in payload.role_ids:
            permission = DocumentRolePermission(
                document_id=document_id,
                role_id=role_id,
                granted_by=current_user.id,
                created_at=datetime.now(timezone.utc),
            )
            db.add(permission)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return DocumentPermissionUpdateResponse(
        document_id=document_id,
        role_ids=payload.role_ids,
    )
