"""add task archive and workspace fields

Revision ID: 20260603_0006
Revises: 20260602_0005
Create Date: 2026-06-03
"""

from alembic import op
import sqlalchemy as sa


revision = "20260603_0006"
down_revision = "20260602_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("evaluation_tasks") as batch_op:
        batch_op.add_column(
            sa.Column(
                "workspace_id",
                sa.String(length=100),
                nullable=False,
                server_default="default",
            )
        )
        batch_op.add_column(sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index("idx_evaluation_tasks_workspace_id", ["workspace_id"])
        batch_op.create_index("idx_evaluation_tasks_archived_at", ["archived_at"])

    with op.batch_alter_table("agent_configs") as batch_op:
        batch_op.add_column(
            sa.Column(
                "workspace_id",
                sa.String(length=100),
                nullable=False,
                server_default="default",
            )
        )
        batch_op.create_index("idx_agent_configs_workspace_id", ["workspace_id"])


def downgrade() -> None:
    with op.batch_alter_table("agent_configs") as batch_op:
        batch_op.drop_index("idx_agent_configs_workspace_id")
        batch_op.drop_column("workspace_id")

    with op.batch_alter_table("evaluation_tasks") as batch_op:
        batch_op.drop_index("idx_evaluation_tasks_archived_at")
        batch_op.drop_index("idx_evaluation_tasks_workspace_id")
        batch_op.drop_column("archived_at")
        batch_op.drop_column("workspace_id")
