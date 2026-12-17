from __future__ import annotations
from datetime import datetime

from sqlalchemy import Identity, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base



from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Identity, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.document_role_permissions import DocumentRolePermission
class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(
        Identity(),
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    users: Mapped[list["User"]] = relationship(
        back_populates="role",
    )
    document_permissions: Mapped[list["DocumentRolePermission"]] = relationship(
    back_populates="role",
    )