from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.support_request import SupportRequest


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    proposed_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )

    request_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )

    decision_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    rejection_reason: Mapped[str | None] = mapped_column(
    Text,
    nullable=True,
    )

    support_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("support_requests.id"),
        unique=True,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
       
    )

    proposed_by_user: Mapped["User"] = relationship(
        back_populates="proposed_approvals",
        foreign_keys=[proposed_by],
    )

    reviewed_by_user: Mapped["User | None"] = relationship(
        back_populates="reviewed_approvals",
        foreign_keys=[reviewed_by],
    )

    support_request: Mapped["SupportRequest | None"] = relationship(
        back_populates="approval",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_approvals_status",
        ),
                CheckConstraint(
            """
            (
                status = 'pending'
                AND reviewed_by IS NULL
                AND decision_at IS NULL
                AND rejection_reason IS NULL
                AND support_request_id IS NULL
            )
            OR
            (
                status = 'approved'
                AND reviewed_by IS NOT NULL
                AND decision_at IS NOT NULL
                AND rejection_reason IS NULL
                AND support_request_id IS NOT NULL
            )
            OR
            (
                status = 'rejected'
                AND reviewed_by IS NOT NULL
                AND decision_at IS NOT NULL
                AND rejection_reason IS NOT NULL
                AND LENGTH(TRIM(rejection_reason)) > 0
                AND support_request_id IS NULL
            )
            """,
            name="ck_approvals_state_consistency",
        ),
        Index("ix_approvals_proposed_by", "proposed_by"),
        Index("ix_approvals_status", "status"),
    )