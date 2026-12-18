
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.workflow import (
    SupportRequestProposalCreate,
    SupportRequestProposalResponse,
    WorkflowAgentRequest,
    WorkflowAgentResponse,
)
from app.services.workflow_agent import run_workflow_agent
from app.services.workflow_proposal_service import (
    create_support_request_proposal_record,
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
    return create_support_request_proposal_record(
        payload=payload,
        request=request,
        db=db,
        current_user=current_user,
    )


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
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Workflow assistant could not process the request.",
        ) from exc