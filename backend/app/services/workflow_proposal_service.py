from datetime import UTC, datetime

from fastapi import Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.workflow import (
    SupportRequestProposalCreate,
    SupportRequestProposalResponse,
)


def create_support_request_proposal_record(
    payload: SupportRequestProposalCreate,
    request: Request,
    db: Session,
    current_user: User,
) -> SupportRequestProposalResponse:
    """Create a support request proposal and its audit record."""

    now = datetime.now(UTC)

    approval = Approval(
        proposed_by=current_user.id,
        request_payload=payload.model_dump(),
        status="pending",
        created_at=now,
    )

    try:
        db.add(approval)
        db.flush()

        audit_log = AuditLog(
            user_id=current_user.id,
            action="support_request.proposed",
            entity_type="approval",
            entity_id=approval.id,
            details={"status": "pending"},
            ip_address=request.client.host if request.client else None,
            created_at=now,
        )

        db.add(audit_log)
        db.commit()
        db.refresh(approval)

    except SQLAlchemyError:
        db.rollback()
        raise

    return SupportRequestProposalResponse(
        approval_id=approval.id,
        status=approval.status,
        proposed_by=approval.proposed_by,
        created_at=approval.created_at,
    )