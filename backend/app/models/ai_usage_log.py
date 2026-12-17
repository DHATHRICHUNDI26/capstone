from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class AIUsageLog(Base):
    __tablename__ = "ai_usage_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    operation: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    input_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    output_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    latency_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 6),
        nullable=False,
        default=Decimal("0"),
        server_default="0",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
       
    )

    user: Mapped["User | None"] = relationship(
        back_populates="ai_usage_logs",
    )

    __table_args__ = (
        CheckConstraint(
            "input_tokens >= 0",
            name="ck_ai_usage_logs_input_tokens",
        ),
        CheckConstraint(
            "output_tokens >= 0",
            name="ck_ai_usage_logs_output_tokens",
        ),
        CheckConstraint(
            "latency_ms >= 0",
            name="ck_ai_usage_logs_latency_ms",
        ),
        CheckConstraint(
            "estimated_cost >= 0",
            name="ck_ai_usage_logs_estimated_cost",
        ),
        CheckConstraint(
            "status IN ('success', 'failure')",
            name="ck_ai_usage_logs_status",
        ),
        Index("ix_ai_usage_logs_created_at", "created_at"),
        Index("ix_ai_usage_logs_user_id", "user_id"),
    )