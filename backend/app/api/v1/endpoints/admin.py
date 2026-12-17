from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.approval import Approval
from app.models.document import Document
from app.models.user import User
router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)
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
    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_documents": total_documents,
        "pending_approvals": pending_approvals,
    }
