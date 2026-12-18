from uuid import UUID

from fastapi import HTTPException, Request
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models.support_request import SupportRequest
from app.schemas.workflow import SupportRequestProposalCreate
from app.services.workflow_proposal_service import (
    create_support_request_proposal_record,
)


def execute_workflow_tool(
    function_name: str,
    arguments: dict,
    db: Session,
    current_user,
    request: Request,
) -> dict:
    """Validate and execute an approved workflow tool."""
    if not isinstance(arguments, dict):
        raise HTTPException(
            status_code=400,
            detail="Function arguments must be an object.",
        )
    if function_name == "create_support_request":
        if current_user.role.name != "Employee":
            raise HTTPException(
                status_code=403,
                detail="Not authorized to propose support requests.",
            )
        try:
            payload = SupportRequestProposalCreate.model_validate(arguments)
        except ValidationError as exc:
            raise HTTPException(
                status_code=400,
                detail="Invalid support request arguments.",
            ) from exc
        result = create_support_request_proposal_record(
            payload=payload,
            request=request,
            db=db,
            current_user=current_user,
        )
        return {
            "success": True,
            "approval_id": str(result.approval_id),
            "status": result.status,
            "message": "Support request proposal submitted for approval.",
        }
    if function_name == "get_support_request_status":
        if current_user.role.name not in {"Admin", "Employee"}:
            raise HTTPException(
                status_code=403,
                detail="Not authorized to access support requests.",
            )
        request_id = arguments.get("support_request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            raise HTTPException(
                status_code=400,
                detail="A valid support_request_id is required.",
            )
        try:
            support_request_uuid = UUID(request_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail="Invalid support request ID.",
            ) from exc
        query = db.query(SupportRequest).filter(
            SupportRequest.id == support_request_uuid
        )
        if current_user.role.name == "Employee":
            query = query.filter(
                SupportRequest.created_by == current_user.id
            )
        support_request = query.first()
        if support_request is None:
            raise HTTPException(
                status_code=404,
                detail="Support request not found.",
            )
        return {
            "success": True,
            "support_request_id": str(support_request.id),
            "status": support_request.status,
        }
    raise HTTPException(
        status_code=400,
        detail="Unsupported workflow function.",
    )
