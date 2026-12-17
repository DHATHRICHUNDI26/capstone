"""enforce proposer review on rejected approvals

Revision ID: fd7636b1c8e9
Revises: fc7a23df308a
"""

from typing import Sequence, Union

from alembic import op

revision: str = "fd7636b1c8e9"
down_revision: Union[str, Sequence[str], None] = "fc7a23df308a"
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
            AND rejection_reason IS NOT NULL
            AND LENGTH(TRIM(rejection_reason)) > 0
            AND support_request_id IS NULL
        )
        """,
    )