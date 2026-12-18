from datetime import datetime
from math import ceil
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.ai_usage_log import AIUsageLog
from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.document_processing_log import DocumentProcessingLog
from app.models.user import User

router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)
def _validate_date_range(
    start_date: datetime | None,
    end_date: datetime | None,
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be earlier than or equal to end_date.",
        )
def _ai_usage_filters(
    start_date: datetime | None,
    end_date: datetime | None,
    model_name: str | None,
    operation: str | None,
    usage_status: str | None,
):
    filters = []
    if start_date:
        filters.append(AIUsageLog.created_at >= start_date)
    if end_date:
        filters.append(AIUsageLog.created_at <= end_date)
    if model_name:
        filters.append(AIUsageLog.model_name == model_name)
    if operation:
        filters.append(AIUsageLog.operation == operation)
    if usage_status:
        filters.append(AIUsageLog.status == usage_status)
    return filters
def _ai_usage_summary(db: Session, filters: list):
    query = (
        select(
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(
                func.sum(
                    case(
                        (AIUsageLog.status == "success", 1),
                        else_=0,
                    )
                ),
                0,
            ).label("successful_requests"),
            func.coalesce(
                func.sum(
                    case(
                        (AIUsageLog.status == "failure", 1),
                        else_=0,
                    )
                ),
                0,
            ).label("failed_requests"),
            func.coalesce(
                func.sum(AIUsageLog.input_tokens),
                0,
            ).label("input_tokens"),
            func.coalesce(
                func.sum(AIUsageLog.output_tokens),
                0,
            ).label("output_tokens"),
            func.coalesce(
                func.avg(AIUsageLog.latency_ms),
                0,
            ).label("average_latency_ms"),
        )
        .where(*filters)
    )
    result = db.execute(query).mappings().one()
    input_tokens = int(result["input_tokens"] or 0)
    output_tokens = int(result["output_tokens"] or 0)
    return {
        "total_requests": int(result["total_requests"] or 0),
        "successful_requests": int(result["successful_requests"] or 0),
        "failed_requests": int(result["failed_requests"] or 0),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "average_latency_ms": round(
            float(result["average_latency_ms"] or 0)
        ),
    }
@router.get("/dashboard")
def get_admin_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
):
    total_users = db.scalar(
        select(func.count()).select_from(User)
    ) or 0
    active_users = db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.is_active.is_(True))
    ) or 0
    total_documents = db.scalar(
        select(func.count()).select_from(Document)
    ) or 0
    pending_approvals = db.scalar(
        select(func.count())
        .select_from(Approval)
        .where(Approval.status == "pending")
    ) or 0
    ai_usage = _ai_usage_summary(db, [])
    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_documents": total_documents,
        "pending_approvals": pending_approvals,
        "ai_usage": ai_usage,
    }
@router.get("/ai-usage")
def get_ai_usage(
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    model_name: str | None = None,
    operation: str | None = None,
    usage_status: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
):
    _validate_date_range(start_date, end_date)
    filters = _ai_usage_filters(
        start_date,
        end_date,
        model_name,
        operation,
        usage_status,
    )
    summary = _ai_usage_summary(db, filters)
    model_rows = db.execute(
        select(
            AIUsageLog.model_name,
            func.count(AIUsageLog.id).label("requests"),
            func.coalesce(
                func.sum(AIUsageLog.input_tokens), 0
            ).label("input_tokens"),
            func.coalesce(
                func.sum(AIUsageLog.output_tokens), 0
            ).label("output_tokens"),
        )
        .where(*filters)
        .group_by(AIUsageLog.model_name)
        .order_by(AIUsageLog.model_name)
    ).mappings().all()
    operation_rows = db.execute(
        select(
            AIUsageLog.operation,
            func.count(AIUsageLog.id).label("requests"),
            func.coalesce(
                func.sum(AIUsageLog.input_tokens), 0
            ).label("input_tokens"),
            func.coalesce(
                func.sum(AIUsageLog.output_tokens), 0
            ).label("output_tokens"),
        )
        .where(*filters)
        .group_by(AIUsageLog.operation)
        .order_by(AIUsageLog.operation)
    ).mappings().all()
    total = db.scalar(
        select(func.count())
        .select_from(AIUsageLog)
        .where(*filters)
    ) or 0
    usage_records = db.scalars(
        select(AIUsageLog)
        .where(*filters)
        .order_by(
            AIUsageLog.created_at.desc(),
            AIUsageLog.id,
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "summary": summary,
        "by_model": [
            {
                "model_name": row["model_name"],
                "requests": int(row["requests"]),
                "input_tokens": int(row["input_tokens"]),
                "output_tokens": int(row["output_tokens"]),
            }
            for row in model_rows
        ],
        "by_operation": [
            {
                "operation": row["operation"],
                "requests": int(row["requests"]),
                "input_tokens": int(row["input_tokens"]),
                "output_tokens": int(row["output_tokens"]),
            }
            for row in operation_rows
        ],
        "items": [
            {
                "id": str(record.id),
                "user_id": str(record.user_id) if record.user_id else None,
                "model_name": record.model_name,
                "operation": record.operation,
                "input_tokens": record.input_tokens,
                "output_tokens": record.output_tokens,
                "total_tokens": (
                    record.input_tokens + record.output_tokens
                ),
                "latency_ms": record.latency_ms,
                "status": record.status,
                "created_at": record.created_at,
            }
            for record in usage_records
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total / page_size) if total else 0,
        "cost_tracking_configured": False,
    }
@router.get("/audit-logs")
def get_audit_logs(
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
):
    _validate_date_range(start_date, end_date)
    filters = []
    if start_date:
        filters.append(AuditLog.created_at >= start_date)
    if end_date:
        filters.append(AuditLog.created_at <= end_date)
    if action:
        filters.append(AuditLog.action == action)
    if entity_type:
        filters.append(AuditLog.entity_type == entity_type)
    total = db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(*filters)
    ) or 0
    records = db.scalars(
        select(AuditLog)
        .where(*filters)
        .order_by(
            AuditLog.created_at.desc(),
            AuditLog.id,
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [
            {
                "id": str(record.id),
                "user_id": str(record.user_id) if record.user_id else None,
                "action": record.action,
                "entity_type": record.entity_type,
                "entity_id": (
                    str(record.entity_id) if record.entity_id else None
                ),
                "details": record.details,
                "ip_address": record.ip_address,
                "created_at": record.created_at,
            }
            for record in records
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total / page_size) if total else 0,
    }
@router.get("/document-processing-logs")
def get_document_processing_logs(
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    processing_status: str | None = Query(
        default=None,
        alias="status",
        pattern="^(processing|completed|failed)$",
    ),
    document_id: UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
):
    _validate_date_range(start_date, end_date)

    filters = []

    if start_date:
        filters.append(
            DocumentProcessingLog.started_at >= start_date
        )

    if end_date:
        filters.append(
            DocumentProcessingLog.started_at <= end_date
        )

    if processing_status:
        filters.append(
            DocumentProcessingLog.status == processing_status
        )

    if document_id:
        filters.append(
            DocumentProcessingLog.document_id == document_id
        )

    total = db.scalar(
        select(func.count())
        .select_from(DocumentProcessingLog)
        .where(*filters)
    ) or 0

    records = db.execute(
        select(
            DocumentProcessingLog,
            Document.title.label("document_title"),
            Document.original_filename.label("original_filename"),
        )
        .join(
            Document,
            Document.id == DocumentProcessingLog.document_id,
        )
        .where(*filters)
        .order_by(
            DocumentProcessingLog.started_at.desc(),
            DocumentProcessingLog.id,
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [
            {
                "id": str(record.DocumentProcessingLog.id),
                "document_id": str(
                    record.DocumentProcessingLog.document_id
                ),
                "document_title": record.document_title,
                "original_filename": record.original_filename,
                "attempt_number": (
                    record.DocumentProcessingLog.attempt_number
                ),
                "status": record.DocumentProcessingLog.status,
                "started_at": record.DocumentProcessingLog.started_at,
                "completed_at": record.DocumentProcessingLog.completed_at,
                "error_message": (
                    record.DocumentProcessingLog.error_message
                ),
            }
            for record in records
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total / page_size) if total else 0,
    }