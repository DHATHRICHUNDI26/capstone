import logging
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import func, select
from app.core.database import SessionLocal
from app.models.document import Document
from app.models.document_processing_log import DocumentProcessingLog
from app.services.document_indexing import index_document
from app.services.vector_store import vector_store
logger = logging.getLogger(__name__)
def process_document(document_id: str) -> None:
    """
    Process a document using an independent database session.
    Creates a processing attempt, indexes the document, updates
    processing status, and preserves previous successful vectors
    until the new attempt succeeds.
    """
    document_uuid = UUID(document_id)
    with SessionLocal() as db:
        # Retrieve and lock the document to prevent concurrent attempts.
        document = db.scalar(
            select(Document)
            .where(Document.id == document_uuid)
            .with_for_update()
        )
        if document is None:
            logger.error("Document %s does not exist.", document_id)
            return
        if document.processing_status == "processing":
            logger.warning(
                "Document %s is already being processed.",
                document_id,
            )
            return
        # Determine the next processing attempt.
        previous_attempt = db.scalar(
            select(func.max(DocumentProcessingLog.attempt_number))
            .where(
                DocumentProcessingLog.document_id == document_uuid
            )
        )
        attempt_number = (previous_attempt or 0) + 1
        now = datetime.now(timezone.utc)
        # Create processing log.
        processing_log = DocumentProcessingLog(
            document_id=document_uuid,
            attempt_number=attempt_number,
            status="processing",
            error_message=None,
            started_at=now,
            completed_at=None,
            created_at=now,
        )
        document.processing_status = "processing"
        document.error_message = None
        document.updated_at = now
        db.add(processing_log)
        db.commit()
        # Preserve document information before indexing.
        file_path = document.file_path
        file_type = f".{document.file_type}"
        title = document.title
        uploaded_by = document.uploaded_by
        try:
            # Extract, chunk, embed, and index the document.
            index_document(
                document_id=document_id,
                attempt_number=attempt_number,
                file_path=file_path,
                file_type=file_type,
                title=title,
                user_id=uploaded_by,
            )
            # Mark processing as successful.
            completed_at = datetime.now(timezone.utc)
            processing_log.status = "completed"
            processing_log.completed_at = completed_at
            processing_log.error_message = None
            document.processing_status = "completed"
            document.error_message = None
            document.updated_at = completed_at
            # Commit successful database status before deleting
            # previous vectors.
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.exception(
                "Document processing failed: %s",
                document_id,
            )
            # Record the failed attempt.
            failed_at = datetime.now(timezone.utc)
            failed_document = db.get(Document, document_uuid)
            failed_log = db.scalar(
                select(DocumentProcessingLog).where(
                    DocumentProcessingLog.document_id == document_uuid,
                    DocumentProcessingLog.attempt_number == attempt_number,
                )
            )
            if failed_document is not None:
                failed_document.processing_status = "failed"
                failed_document.error_message = str(exc)
                failed_document.updated_at = failed_at
            if failed_log is not None:
                failed_log.status = "failed"
                failed_log.error_message = str(exc)
                failed_log.completed_at = failed_at
            db.commit()
            # Remove only vectors belonging to the failed attempt.
            try:
                vector_store.delete_document_attempt(
                    document_id=document_id,
                    attempt_number=attempt_number,
                )
            except Exception:
                logger.exception(
                    "Failed to clean up vectors for document %s, attempt %s.",
                    document_id,
                    attempt_number,
                )
            return
        # The new attempt succeeded. Previous vectors can now be removed.
        try:
            vector_store.delete_previous_attempts(
                document_id=document_id,
                successful_attempt_number=attempt_number,
            )
        except Exception:
            # Do not mark successful processing as failed because cleanup
            # of older vectors failed.
            logger.exception(
                "Previous vector cleanup failed for document %s.",
                document_id,
            )

