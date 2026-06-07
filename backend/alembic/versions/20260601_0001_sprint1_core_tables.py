"""create sprint1 core tables

Revision ID: 20260601_0001
Revises:
Create Date: 2026-06-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260601_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "evaluation_tasks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("source_type", sa.String(length=30), nullable=False),
        sa.Column("builtin_key", sa.String(length=100), nullable=True),
        sa.Column("raw_instruction", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "task_specs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("flow_nodes", sa.JSON(), nullable=False),
        sa.Column("knowledge_points", sa.JSON(), nullable=False),
        sa.Column("constraints", sa.JSON(), nullable=False),
        sa.Column("fatal_rules", sa.JSON(), nullable=False),
        sa.Column("ending_conditions", sa.JSON(), nullable=False),
        sa.Column("raw_spec", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("validation_errors", sa.JSON(), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["evaluation_tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_task_specs_task_id"), "task_specs", ["task_id"], unique=False)
    op.create_table(
        "evaluation_criteria",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("task_spec_id", sa.String(length=36), nullable=False),
        sa.Column("criterion_key", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("required", sa.Boolean(), nullable=False),
        sa.Column("score_dimension", sa.String(length=50), nullable=False),
        sa.Column("judge_method", sa.String(length=30), nullable=False),
        sa.Column("pass_condition", sa.Text(), nullable=False),
        sa.Column("trigger_condition", sa.Text(), nullable=True),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(length=30), nullable=False),
        sa.Column("evidence_required", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["evaluation_tasks.id"]),
        sa.ForeignKeyConstraint(["task_spec_id"], ["task_specs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_evaluation_criteria_task_id"),
        "evaluation_criteria",
        ["task_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluation_criteria_task_spec_id"),
        "evaluation_criteria",
        ["task_spec_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_evaluation_criteria_task_spec_id"), table_name="evaluation_criteria")
    op.drop_index(op.f("ix_evaluation_criteria_task_id"), table_name="evaluation_criteria")
    op.drop_table("evaluation_criteria")
    op.drop_index(op.f("ix_task_specs_task_id"), table_name="task_specs")
    op.drop_table("task_specs")
    op.drop_table("evaluation_tasks")

