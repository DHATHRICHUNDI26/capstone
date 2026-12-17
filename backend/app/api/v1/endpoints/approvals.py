
from datetime import datetime, timezone
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
)
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.support_request import SupportRequest
from app.models.user import User
from app.schemas.approval import (
    ApprovalDetailResponse,
    ApprovalListItem,
    ApprovalListResponse,
    ApprovalRejectRequest,
)

router = APIRouter(prefix="/approvals", tags=["Approvals"])


@router.get(
    "",
    response_model=ApprovalListResponse,
)
def list_approvals(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    approval_status: str | None = Query(
        default=None,
        alias="status",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in {"Admin", "Employee"}:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to view approvals.",
        )

    filters = []

    # Employees can view only their own proposals.
    # Administrators can view all proposals.
    if current_user.role.name == "Employee":
        filters.append(
            Approval.proposed_by == current_user.id
        )

    if approval_status is not None:
        if approval_status not in {
            "pending",
            "approved",
            "rejected",
        }:
            raise HTTPException(
                status_code=422,
                detail="Invalid approval status.",
            )

        filters.append(
            Approval.status == approval_status
        )

    total = db.scalar(
        select(func.count())
        .select_from(Approval)
        .where(*filters)
    ) or 0

    total_pages = (total + page_size - 1) // page_size

    approvals = db.scalars(
        select(Approval)
        .where(*filters)
        .order_by(
            Approval.created_at.desc(),
            Approval.id,
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        ApprovalListItem(
            id=approval.id,
            proposed_by=approval.proposed_by,
            request_payload=approval.request_payload,
            status=approval.status,
            created_at=approval.created_at,
            support_request_id=approval.support_request_id,
        )
        for approval in approvals
    ]

    return ApprovalListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/{approval_id}",
    response_model=ApprovalDetailResponse,
)
def get_approval(
    approval_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.name not in {"Admin", "Employee"}:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to view approvals.",
        )

    approval = db.get(Approval, approval_id)

    if approval is None:
        raise HTTPException(
            status_code=404,
            detail="Approval not found.",
        )

    if (
        current_user.role.name == "Employee"
        and approval.proposed_by != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot view another employee's approval.",
        )

    return approval


def get_pending_approval(
    approval_id: UUID,
    db: Session,
    current_user: User,
):
    # Only administrators can make approval decisions.
    if current_user.role.name != "Admin":
        raise HTTPException(
            status_code=403,
            detail="Only administrators can approve or reject proposals.",
        )

    approval = db.scalars(
        select(Approval)
        .where(Approval.id == approval_id)
        .with_for_update()
    ).first()

    if approval is None:
        raise HTTPException(
            status_code=404,
            detail="Approval not found.",
        )

    if approval.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="This proposal has already been decided.",
        )

    return approval


@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalDetailResponse,
)
def approve_proposal(
    approval_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    approval = get_pending_approval(
        approval_id,
        db,
        current_user,
    )

    now = datetime.now(timezone.utc)

    try:
        payload = approval.request_payload

        # The Employee remains the owner of the resulting ticket.
        support_request = SupportRequest(
            title=payload["title"],
            description=payload["description"],
            category=payload["category"],
            priority=payload["priority"],
            status="open",
            created_by=approval.proposed_by,
            created_at=now,
            updated_at=now,
        )

        db.add(support_request)
        db.flush()

        approval.status = "approved"
        approval.reviewed_by = current_user.id
        approval.decision_at = now
        approval.rejection_reason = None
        approval.support_request_id = support_request.id

        audit_log = AuditLog(
            user_id=current_user.id,
            action="support_request.approved",
            entity_type="approval",
            entity_id=approval.id,
            details={
                "status": "approved",
                "support_request_id": str(support_request.id),
                "proposed_by": str(approval.proposed_by),
            },
            ip_address=(
                request.client.host
                if request.client
                else None
            ),
            created_at=now,
        )

        db.add(audit_log)

        db.commit()
        db.refresh(approval)

    except SQLAlchemyError:
        db.rollback()
        raise

    return approval


@router.post(
    "/{approval_id}/reject",
    response_model=ApprovalDetailResponse,
)
def reject_proposal(
    approval_id: UUID,
    payload: ApprovalRejectRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    approval = get_pending_approval(
        approval_id,
        db,
        current_user,
    )

    now = datetime.now(timezone.utc)

    try:
        approval.status = "rejected"
        approval.reviewed_by = current_user.id
        approval.decision_at = now
        approval.rejection_reason = payload.reason
        approval.support_request_id = None

        audit_log = AuditLog(
            user_id=current_user.id,
            action="support_request.rejected",
            entity_type="approval",
            entity_id=approval.id,
            details={
                "status": "rejected",
                "reason": payload.reason,
                "proposed_by": str(approval.proposed_by),
            },
            ip_address=(
                request.client.host
                if request.client
                else None
            ),
            created_at=now,
        )

        db.add(audit_log)

        db.commit()
        db.refresh(approval)

    except SQLAlchemyError:
        db.rollback()
        raise

    return approval
