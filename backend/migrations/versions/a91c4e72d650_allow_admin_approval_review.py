"""allow admin review of employee approval proposals
Revision ID: a91c4e72d650
Revises: fd7636b1c8e9
"""
from typing import Sequence, Union
from alembic import op
revision: str = "a91c4e72d650"
down_revision: Union[str, Sequence[str], None] = "fd7636b1c8e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
def upgrade() -> None:
    op.drop_constraint(
        "ck_approvals_state_consistency",
        "approvals",
        type_="check",
    )
    op.create_check_constraint(
        "ck_approvals_state_consistency",
        "approvals",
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
    )
def downgrade() -> None:
    op.drop_constraint(
        "ck_approvals_state_consistency",
        "approvals",
        type_="check",
    )
    op.create_check_constraint(
        "ck_approvals_state_consistency",
        "approvals",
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
            AND reviewed_by = proposed_by
            AND rejection_reason IS NOT NULL
            AND LENGTH(TRIM(rejection_reason)) > 0
            AND support_request_id IS NULL
        )
        """,
    )
