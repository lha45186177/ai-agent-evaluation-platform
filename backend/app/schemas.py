from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer

from app.criterion_metadata import visible_trigger_condition


class BuiltinTaskSummary(BaseModel):
    key: str
    name: str
    description: str
    goal: str


class EvaluationTaskCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    source_type: Literal["builtin", "pasted_text"]
    builtin_key: str | None = None
    raw_instruction: str | None = None


class EvaluationTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    source_type: str
    builtin_key: str | None
    raw_instruction: str
    status: str
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ExcelImportTaskRead(BaseModel):
    task_id: str
    name: str
    source_type: str
    raw_instruction_preview: str


class ExcelImportRowErrorRead(BaseModel):
    row_index: int
    reason: str


class ExcelImportResultRead(BaseModel):
    imported_count: int
    skipped_count: int
    tasks: list[ExcelImportTaskRead]
    errors: list[ExcelImportRowErrorRead]


class TaskSpecRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    version: int
    role: str
    goal: str
    flow_nodes: list[dict[str, Any]]
    knowledge_points: list[dict[str, Any]]
    constraints: list[dict[str, Any]]
    fatal_rules: list[dict[str, Any]]
    ending_conditions: list[str]
    raw_spec: dict[str, Any]
    status: str
    validation_errors: list[str] | None
    confirmed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class EvaluationCriterionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    task_spec_id: str
    criterion_key: str
    name: str
    category: str
    description: str
    required: bool
    score_dimension: str
    judge_method: str
    pass_condition: str
    trigger_condition: str | None
    check_type: str
    target_behavior: str | None
    forbidden_behavior: str | None
    fail_condition: str | None
    pass_examples: list[str]
    fail_examples: list[str]
    weight: float
    severity: str
    evidence_required: bool
    created_at: datetime

    @field_serializer("trigger_condition")
    def serialize_trigger_condition(self, value: str | None) -> str | None:
        return visible_trigger_condition(value)


class GeneratedTaskSpecRead(BaseModel):
    task: EvaluationTaskRead
    task_spec: TaskSpecRead
    criteria: list[EvaluationCriterionRead]


class TestCaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    test_case_key: str
    user_type: str
    scenario_name: str
    test_goal: str
    behavior_strategy: str
    test_case_source: str
    user_simulator_source: str
    fallback_reason: str | None
    target_criteria_ids: list[str]
    user_profile: dict[str, Any]
    hidden_information: dict[str, Any]
    behavior_script: list[str]
    trigger_strategy: str
    expected_agent_behavior: str
    stop_condition: str
    expected_labels: dict[str, Any]
    status: str
    created_at: datetime
    updated_at: datetime


class GeneratedTestCasesRead(BaseModel):
    task: EvaluationTaskRead
    generated_count: int
    requested_test_case_source: str
    effective_test_case_source: str
    fallback_reason: str | None
    test_cases: list[TestCaseRead]


class TestCaseGenerateRequest(BaseModel):
    test_case_source: Literal["rule_based", "llm_generated"] = Field(
        default="rule_based",
        description="Generate fixed regression cases or task-specific AI cases.",
    )


class ConversationTurnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    turn_number: int
    speaker: str
    content: str
    created_at: datetime


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    test_case_id: str
    test_case_key: str
    user_type: str
    run_index: int
    agent_source: str
    user_simulator_source: str
    fallback_reason: str | None
    status: str
    failure_reason: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    turns: list[ConversationTurnRead] = []


class ConversationRunRequest(BaseModel):
    runs_per_case: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Number of Conversations to run for each TestCase.",
    )
    fail_test_case_key: str | None = Field(
        default=None,
        description="Debug/test only. Fail the first Conversation for the matching TestCase key.",
    )
    agent_source: Literal["mock", "real_model"] = Field(
        default="mock",
        description="Agent under test: local mock agent or backend-configured real model.",
    )
    user_simulator_source: Literal["rule_based", "llm_based"] = Field(
        default="rule_based",
        description="Generate user turns from fixed regression scripts or the configured model.",
    )
    agent_config_id: str | None = Field(
        default=None,
        description="Configured target Agent to test when agent_source is real_model.",
    )


class ConversationRunRead(BaseModel):
    task: EvaluationTaskRead
    planned_count: int
    completed_count: int
    failed_count: int
    conversations: list[ConversationRead]


class ModelConfigStatusRead(BaseModel):
    configured: bool
    provider: str
    base_url_configured: bool
    model_name: str | None


class ModelConfigTestRead(BaseModel):
    configured: bool
    success: bool
    provider: str
    model_name: str | None
    message: str


class AgentConfigCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    provider: Literal["openai_compatible"] = "openai_compatible"
    base_url: str = Field(min_length=1)
    model_name: str = Field(min_length=1, max_length=200)
    api_key: str = Field(min_length=1)
    system_prompt: str = Field(min_length=1)
    temperature: float = Field(default=0.2, ge=0, le=2)
    timeout_seconds: float = Field(default=30.0, ge=1, le=600)


class AgentConfigUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    provider: Literal["openai_compatible"] | None = None
    base_url: str | None = Field(default=None, min_length=1)
    model_name: str | None = Field(default=None, min_length=1, max_length=200)
    api_key: str | None = Field(default=None, min_length=1)
    system_prompt: str | None = Field(default=None, min_length=1)
    temperature: float | None = Field(default=None, ge=0, le=2)
    timeout_seconds: float | None = Field(default=None, ge=1, le=600)


class AgentConfigRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    provider: str
    base_url: str
    model_name: str
    api_key_configured: bool
    system_prompt: str
    temperature: float
    timeout_seconds: float
    archived_at: datetime | None
    used_in_history: bool = False
    created_at: datetime
    updated_at: datetime


class AgentConfigTestRead(BaseModel):
    success: bool
    provider: str
    model_name: str
    message: str


class CheckResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    conversation_id: str
    criterion_id: str
    criterion_key: str
    criterion_name: str
    category: str
    passed: bool
    triggered: bool
    score_delta: float
    severity: str
    reason: str
    evidence_turn_ids: list[str]
    judge_method: str
    evaluator_output: dict[str, Any] | None
    visibility: str
    diagnostic_code: str | None
    created_at: datetime


class EvidenceItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    conversation_id: str
    check_result_id: str
    criterion_id: str
    criterion_key: str
    criterion_name: str
    turn_ids: list[str]
    quote_text: str
    judgement: str
    deduction_reason: str
    created_at: datetime


class EvaluationResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    conversation_id: str
    test_case_key: str
    user_type: str
    overall_score: float
    dimension_scores: dict[str, float]
    risk_level: str
    task_completed: bool
    fatal_rule_hit: bool
    summary: str
    confidence_flags: list[str] | None
    created_at: datetime


class EvaluationRunRead(BaseModel):
    task: EvaluationTaskRead
    evaluated_count: int
    skipped_count: int
    evaluation_results: list[EvaluationResultRead]


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    report_type: str
    status: str
    overall_score: float | None
    dimension_scores: dict[str, Any] | None
    risk_level: str | None
    fatal_summary: str | None
    user_type_breakdown: list[dict[str, Any]] | None
    report_json: dict[str, Any] | None
    markdown_content: str | None
    failure_reason: str | None
    generated_at: datetime | None
    created_at: datetime
    task: EvaluationTaskRead


class ReportMarkdownRead(BaseModel):
    report_id: str
    task_id: str
    markdown_content: str
