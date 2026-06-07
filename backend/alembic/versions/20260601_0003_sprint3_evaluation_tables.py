"""create sprint3 evaluation tables

Revision ID: 20260601_0003
Revises: 20260601_0002
Create Date: 2026-06-01 00:03:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "20260601_0003"
down_revision: Union[str, None] = "20260601_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "check_results",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("conversation_id", sa.String(length=36), nullable=False),
        sa.Column("criterion_id", sa.String(length=36), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("triggered", sa.Boolean(), nullable=False),
        sa.Column("score_delta", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(length=30), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("evidence_turn_ids", sa.JSON(), nullable=False),
        sa.Column("judge_method", sa.String(length=30), nullable=False),
        sa.Column("evaluator_output", sa.JSON(), nullable=True),
        sa.Column("visibility", sa.String(length=30), nullable=False),
        sa.Column("diagnostic_code", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"]),
        sa.ForeignKeyConstraint(["criterion_id"], ["evaluation_criteria.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["evaluation_tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_check_results_conversation", "check_results", ["conversation_id"])
    op.create_index("idx_check_results_criterion", "check_results", ["criterion_id"])
    op.create_index("idx_check_results_severity", "check_results", ["task_id", "severity"])
    op.create_index("idx_check_results_task_visibility", "check_results", ["task_id", "visibility"])

    op.create_table(
        "evidence_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("conversation_id", sa.String(length=36), nullable=False),
        sa.Column("check_result_id", sa.String(length=36), nullable=False),
        sa.Column("criterion_id", sa.String(length=36), nullable=False),
        sa.Column("turn_ids", sa.JSON(), nullable=False),
        sa.Column("quote_text", sa.Text(), nullable=False),
        sa.Column("judgement", sa.Text(), nullable=False),
        sa.Column("deduction_reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["check_result_id"], ["check_results.id"]),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"]),
        sa.ForeignKeyConstraint(["criterion_id"], ["evaluation_criteria.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["evaluation_tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_evidence_items_check_result", "evidence_items", ["check_result_id"])
    op.create_index("idx_evidence_items_conversation", "evidence_items", ["conversation_id"])
    op.create_index("idx_evidence_items_criterion", "evidence_items", ["criterion_id"])
    op.create_index("idx_evidence_items_task_id", "evidence_items", ["task_id"])

    op.create_table(
        "evaluation_results",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("conversation_id", sa.String(length=36), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("dimension_scores", sa.JSON(), nullable=False),
        sa.Column("risk_level", sa.String(length=30), nullable=False),
        sa.Column("task_completed", sa.Boolean(), nullable=False),
        sa.Column("fatal_rule_hit", sa.Boolean(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("confidence_flags", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["evaluation_tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_evaluation_results_conversation", "evaluation_results", ["conversation_id"])
    op.create_index("idx_evaluation_results_risk", "evaluation_results", ["task_id", "risk_level"])
    op.create_index("idx_evaluation_results_task_id", "evaluation_results", ["task_id"])


def downgrade() -> None:
    op.drop_index("idx_evaluation_results_task_id", table_name="evaluation_results")
    op.drop_index("idx_evaluation_results_risk", table_name="evaluation_results")
    op.drop_index("idx_evaluation_results_conversation", table_name="evaluation_results")
    op.drop_table("evaluation_results")

    op.drop_index("idx_evidence_items_task_id", table_name="evidence_items")
    op.drop_index("idx_evidence_items_criterion", table_name="evidence_items")
    op.drop_index("idx_evidence_items_conversation", table_name="evidence_items")
    op.drop_index("idx_evidence_items_check_result", table_name="evidence_items")
    op.drop_table("evidence_items")

    op.drop_index("idx_check_results_task_visibility", table_name="check_results")
    op.drop_index("idx_check_results_severity", table_name="check_results")
    op.drop_index("idx_check_results_criterion", table_name="check_results")
    op.drop_index("idx_check_results_conversation", table_name="check_results")
    op.drop_table("check_results")
