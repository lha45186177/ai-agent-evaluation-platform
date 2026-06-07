"""create sprint4 reports table

Revision ID: 20260601_0004
Revises: 20260601_0003
Create Date: 2026-06-01 00:04:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "20260601_0004"
down_revision: Union[str, None] = "20260601_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "reports",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("report_type", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("dimension_scores", sa.JSON(), nullable=True),
        sa.Column("risk_level", sa.String(length=30), nullable=True),
        sa.Column("fatal_summary", sa.Text(), nullable=True),
        sa.Column("user_type_breakdown", sa.JSON(), nullable=True),
        sa.Column("report_json", sa.JSON(), nullable=True),
        sa.Column("markdown_content", sa.Text(), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["evaluation_tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_reports_task_created", "reports", ["task_id", "created_at"])
    op.create_index("idx_reports_task_status", "reports", ["task_id", "status"])


def downgrade() -> None:
    op.drop_index("idx_reports_task_status", table_name="reports")
    op.drop_index("idx_reports_task_created", table_name="reports")
    op.drop_table("reports")
