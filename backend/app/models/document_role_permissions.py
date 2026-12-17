from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.document import Document
    from app.models.role import Role
    from app.models.user import User


class DocumentRolePermission(Base):
    __tablename__ = "document_role_permissions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id"),
        nullable=False,
    )

    role_id: Mapped[int] = mapped_column(
        ForeignKey("roles.id"),
        nullable=False,
    )

    granted_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
      
    )

    document: Mapped["Document"] = relationship(
        back_populates="role_permissions",
    )

    role: Mapped["Role"] = relationship(
        back_populates="document_permissions",
    )

    granted_by_user: Mapped["User"] = relationship(
        back_populates="granted_document_permissions",
        foreign_keys=[granted_by],
    )

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "role_id",
            name="uq_document_role_permission",
        ),
        Index(
            "ix_document_role_permissions_role_id",
            "role_id",
        ),
    )