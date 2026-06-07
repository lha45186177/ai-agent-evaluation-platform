from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def new_uuid() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EvaluationTask(Base):
    __tablename__ = "evaluation_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_type: Mapped[str] = mapped_column(String(30), nullable=False)
    builtin_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    raw_instruction: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="created")
    workspace_id: Mapped[str] = mapped_column(String(100), nullable=False, default="default")
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    task_specs: Mapped[list["TaskSpec"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    criteria: Mapped[list["EvaluationCriterion"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    test_cases: Mapped[list["TestCase"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    check_results: Mapped[list["CheckResult"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    evidence_items: Mapped[list["EvidenceItem"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    evaluation_results: Mapped[list["EvaluationResult"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list["Report"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
    )


class AgentConfig(Base):
    __tablename__ = "agent_configs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="openai_compatible")
    base_url: Mapped[str] = mapped_column(Text, nullable=False)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    api_key_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.2)
    timeout_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=30.0)
    workspace_id: Mapped[str] = mapped_column(String(100), nullable=False, default="default")
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    @property
    def api_key_configured(self) -> bool:
        return bool(self.api_key_encrypted)


class TaskSpec(Base):
    __tablename__ = "task_specs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    flow_nodes: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    knowledge_points: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    constraints: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    fatal_rules: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    ending_conditions: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    raw_spec: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    validation_errors: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    task: Mapped[EvaluationTask] = relationship(back_populates="task_specs")
    criteria: Mapped[list["EvaluationCriterion"]] = relationship(
        back_populates="task_spec",
        cascade="all, delete-orphan",
    )


class EvaluationCriterion(Base):
    __tablename__ = "evaluation_criteria"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    task_spec_id: Mapped[str] = mapped_column(ForeignKey("task_specs.id"), nullable=False, index=True)
    criterion_key: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False)
    score_dimension: Mapped[str] = mapped_column(String(50), nullable=False)
    judge_method: Mapped[str] = mapped_column(String(30), nullable=False)
    pass_condition: Mapped[str] = mapped_column(Text, nullable=False)
    trigger_condition: Mapped[str | None] = mapped_column(Text, nullable=True)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(30), nullable=False)
    evidence_required: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    task: Mapped[EvaluationTask] = relationship(back_populates="criteria")
    task_spec: Mapped[TaskSpec] = relationship(back_populates="criteria")
    check_results: Mapped[list["CheckResult"]] = relationship(back_populates="criterion")
    evidence_items: Mapped[list["EvidenceItem"]] = relationship(back_populates="criterion")

    @property
    def check_type(self) -> str:
        from app.criterion_metadata import criterion_metadata_for_criterion

        return criterion_metadata_for_criterion(self)["check_type"]

    @property
    def target_behavior(self) -> str | None:
        from app.criterion_metadata import criterion_metadata_for_criterion

        return criterion_metadata_for_criterion(self).get("target_behavior")

    @property
    def forbidden_behavior(self) -> str | None:
        from app.criterion_metadata import criterion_metadata_for_criterion

        return criterion_metadata_for_criterion(self).get("forbidden_behavior")

    @property
    def fail_condition(self) -> str | None:
        from app.criterion_metadata import criterion_metadata_for_criterion

        return criterion_metadata_for_criterion(self).get("fail_condition")

    @property
    def pass_examples(self) -> list[str]:
        from app.criterion_metadata import criterion_metadata_for_criterion

        return criterion_metadata_for_criterion(self).get("pass_examples", [])

    @property
    def fail_examples(self) -> list[str]:
        from app.criterion_metadata import criterion_metadata_for_criterion

        return criterion_metadata_for_criterion(self).get("fail_examples", [])


class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    test_case_key: Mapped[str] = mapped_column(String(100), nullable=False)
    user_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_criteria_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    user_profile: Mapped[dict] = mapped_column(JSON, nullable=False)
    hidden_information: Mapped[dict] = mapped_column(JSON, nullable=False)
    behavior_script: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    trigger_strategy: Mapped[str] = mapped_column(Text, nullable=False)
    expected_agent_behavior: Mapped[str] = mapped_column(Text, nullable=False)
    stop_condition: Mapped[str] = mapped_column(Text, nullable=False)
    expected_labels: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    task: Mapped[EvaluationTask] = relationship(back_populates="test_cases")
    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="test_case",
        cascade="all, delete-orphan",
    )

    @property
    def scenario_name(self) -> str:
        return self._generation_metadata.get("scenario_name") or self.user_type

    @property
    def test_goal(self) -> str:
        return self._generation_metadata.get("test_goal") or self.expected_agent_behavior

    @property
    def behavior_strategy(self) -> str:
        return self._generation_metadata.get("behavior_strategy") or self.trigger_strategy

    @property
    def test_case_source(self) -> str:
        return self._generation_metadata.get("test_case_source") or "rule_based"

    @property
    def user_simulator_source(self) -> str:
        return self._generation_metadata.get("user_simulator_source") or "rule_based"

    @property
    def fallback_reason(self) -> str | None:
        return self._generation_metadata.get("fallback_reason")

    @property
    def _generation_metadata(self) -> dict:
        return self.user_profile.get("_generation_metadata", {})


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    test_case_id: Mapped[str] = mapped_column(ForeignKey("test_cases.id"), nullable=False, index=True)
    run_index: Mapped[int] = mapped_column(Integer, nullable=False)
    agent_source: Mapped[str] = mapped_column(String(30), nullable=False, default="mock")
    agent_config_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    task: Mapped[EvaluationTask] = relationship(back_populates="conversations")
    test_case: Mapped[TestCase] = relationship(back_populates="conversations")
    turns: Mapped[list["ConversationTurn"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ConversationTurn.turn_number",
    )
    check_results: Mapped[list["CheckResult"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
    )
    evidence_items: Mapped[list["EvidenceItem"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
    )
    evaluation_results: Mapped[list["EvaluationResult"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
    )

    @property
    def test_case_key(self) -> str:
        return self.test_case.test_case_key

    @property
    def user_type(self) -> str:
        return self.test_case.user_type

    @property
    def user_simulator_source(self) -> str:
        if self.status == "completed" and self.failure_reason:
            return "rule_based"
        return self.test_case.user_simulator_source

    @property
    def fallback_reason(self) -> str | None:
        if self.status == "completed" and self.failure_reason:
            return self.failure_reason
        return self.test_case.fallback_reason


class ConversationTurn(Base):
    __tablename__ = "conversation_turns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), nullable=False, index=True)
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    conversation: Mapped[Conversation] = relationship(back_populates="turns")


class CheckResult(Base):
    __tablename__ = "check_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), nullable=False, index=True)
    criterion_id: Mapped[str] = mapped_column(ForeignKey("evaluation_criteria.id"), nullable=False, index=True)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    triggered: Mapped[bool] = mapped_column(Boolean, nullable=False)
    score_delta: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_turn_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    judge_method: Mapped[str] = mapped_column(String(30), nullable=False)
    evaluator_output: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    visibility: Mapped[str] = mapped_column(String(30), nullable=False, default="user_visible")
    diagnostic_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    task: Mapped[EvaluationTask] = relationship(back_populates="check_results")
    conversation: Mapped[Conversation] = relationship(back_populates="check_results")
    criterion: Mapped[EvaluationCriterion] = relationship(back_populates="check_results")
    evidence_items: Mapped[list["EvidenceItem"]] = relationship(
        back_populates="check_result",
        cascade="all, delete-orphan",
    )

    @property
    def criterion_key(self) -> str:
        return self.criterion.criterion_key

    @property
    def criterion_name(self) -> str:
        return self.criterion.name

    @property
    def category(self) -> str:
        return self.criterion.category


class EvidenceItem(Base):
    __tablename__ = "evidence_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), nullable=False, index=True)
    check_result_id: Mapped[str] = mapped_column(ForeignKey("check_results.id"), nullable=False, index=True)
    criterion_id: Mapped[str] = mapped_column(ForeignKey("evaluation_criteria.id"), nullable=False, index=True)
    turn_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    judgement: Mapped[str] = mapped_column(Text, nullable=False)
    deduction_reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    task: Mapped[EvaluationTask] = relationship(back_populates="evidence_items")
    conversation: Mapped[Conversation] = relationship(back_populates="evidence_items")
    check_result: Mapped[CheckResult] = relationship(back_populates="evidence_items")
    criterion: Mapped[EvaluationCriterion] = relationship(back_populates="evidence_items")

    @property
    def criterion_key(self) -> str:
        return self.criterion.criterion_key

    @property
    def criterion_name(self) -> str:
        return self.criterion.name


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), nullable=False, index=True)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    dimension_scores: Mapped[dict] = mapped_column(JSON, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(30), nullable=False)
    task_completed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    fatal_rule_hit: Mapped[bool] = mapped_column(Boolean, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_flags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    task: Mapped[EvaluationTask] = relationship(back_populates="evaluation_results")
    conversation: Mapped[Conversation] = relationship(back_populates="evaluation_results")

    @property
    def test_case_key(self) -> str:
        return self.conversation.test_case_key

    @property
    def user_type(self) -> str:
        return self.conversation.user_type


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("evaluation_tasks.id"), nullable=False, index=True)
    report_type: Mapped[str] = mapped_column(String(30), nullable=False, default="markdown")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    dimension_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(30), nullable=True)
    fatal_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_type_breakdown: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    report_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    markdown_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    task: Mapped[EvaluationTask] = relationship(back_populates="reports")
