"""add rejection reason to approvals

Revision ID: fc7a23df308a
Revises: 1da97c08b778
Create Date: 2026-12-16 19:02:10.467837

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'fc7a23df308a'
down_revision: Union[str, Sequence[str], None] = '1da97c08b778'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'approvals',
        sa.Column('rejection_reason', sa.Text(), nullable=True),
    )

    op.drop_constraint(
        'ck_approvals_state_consistency',
        'approvals',
        type_='check',
    )

    op.create_check_constraint(
        'ck_approvals_state_consistency',
        'approvals',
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
            AND reviewed_by = proposed_by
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
    )


def downgrade() -> None:
    op.drop_constraint(
        'ck_approvals_state_consistency',
        'approvals',
        type_='check',
    )

    op.create_check_constraint(
        'ck_approvals_state_consistency',
        'approvals',
        """
        (
            status = 'pending'
            AND reviewed_by IS NULL
            AND decision_at IS NULL
            AND support_request_id IS NULL
        )
        OR
        (
            status = 'approved'
            AND reviewed_by IS NOT NULL
            AND decision_at IS NOT NULL
            AND support_request_id IS NOT NULL
            AND reviewed_by = proposed_by
        )
        OR
        (
            status = 'rejected'
            AND reviewed_by IS NOT NULL
            AND decision_at IS NOT NULL
            AND support_request_id IS NULL
        )
        """,
    )

    op.drop_column('approvals', 'rejection_reason')