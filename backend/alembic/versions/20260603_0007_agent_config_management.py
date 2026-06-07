"""add agent config archive and conversation reference

Revision ID: 20260603_0007
Revises: 20260603_0006
Create Date: 2026-06-03
"""

from alembic import op
import sqlalchemy as sa


revision = "20260603_0007"
down_revision = "20260603_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("agent_configs") as batch_op:
        batch_op.add_column(sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index("idx_agent_configs_archived_at", ["archived_at"])

    with op.batch_alter_table("conversations") as batch_op:
        batch_op.add_column(sa.Column("agent_config_id", sa.String(length=36), nullable=True))
        batch_op.create_index("idx_conversations_agent_config_id", ["agent_config_id"])


def downgrade() -> None:
    with op.batch_alter_table("conversations") as batch_op:
        batch_op.drop_index("idx_conversations_agent_config_id")
        batch_op.drop_column("agent_config_id")

    with op.batch_alter_table("agent_configs") as batch_op:
        batch_op.drop_index("idx_agent_configs_archived_at")
        batch_op.drop_column("archived_at")
