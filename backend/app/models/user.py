from __future__ import annotations
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.role import Role
    from app.models.document import Document
    from app.models.document_role_permissions import DocumentRolePermission
    from app.models.support_request import SupportRequest
    from app.models.approval import Approval
    from app.models.audit_log import AuditLog
    from app.models.ai_usage_log import AIUsageLog

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    role_id: Mapped[int] = mapped_column(
        ForeignKey("roles.id"),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=func.now(),
    )
    uploaded_documents: Mapped[list["Document"]] = relationship(
    back_populates="uploaded_by_user",
    )

    role: Mapped["Role"] = relationship(
        back_populates="users",
    )
    granted_document_permissions: Mapped[list["DocumentRolePermission"]] = relationship(
    back_populates="granted_by_user",
    foreign_keys="DocumentRolePermission.granted_by",
    )
    support_requests: Mapped[list["SupportRequest"]] = relationship(
    back_populates="created_by_user",
    )
    proposed_approvals: Mapped[list["Approval"]] = relationship(
    back_populates="proposed_by_user",
    foreign_keys="Approval.proposed_by",
    )

    reviewed_approvals: Mapped[list["Approval"]] = relationship(
    back_populates="reviewed_by_user",
    foreign_keys="Approval.reviewed_by",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
    back_populates="user",
    )
    ai_usage_logs: Mapped[list["AIUsageLog"]] = relationship(
    back_populates="user",
)

    __table_args__ = (
        Index("ix_users_role_id", "role_id"),
    )
