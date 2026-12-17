from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.workflow import (
    SupportRequestProposalCreate,
    SupportRequestProposalResponse,
)
router = APIRouter(prefix="/workflows", tags=["Workflows"])
@router.post(
    "/support-requests",
    response_model=SupportRequestProposalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_support_request_proposal(
    payload: SupportRequestProposalCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Employee")),
):
    now = datetime.now(timezone.utc)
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
from fastapi import HTTPException
from app.core.dependencies import get_current_user
from app.schemas.workflow import (
    WorkflowAgentRequest,
    WorkflowAgentResponse,
)
from app.services.workflow_agent import run_workflow_agent


@router.post(
    "/agent",
    response_model=WorkflowAgentResponse,
    status_code=status.HTTP_200_OK,
)
def workflow_agent(
    payload: WorkflowAgentRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        answer = run_workflow_agent(
            message=payload.message,
            db=db,
            current_user=current_user,
            request=request,
        )
        return WorkflowAgentResponse(answer=answer)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Workflow assistant could not process the request.",
        )