from copy import deepcopy
import logging
import re

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.builtin_tasks import get_builtin_task
from app.criterion_metadata import attach_check_metadata
from app.errors import DomainError
from app.models import EvaluationCriterion, EvaluationTask, TaskSpec, utc_now
from app.schemas import EvaluationTaskCreate
from app.task_instruction_services import (
    AIEvaluationCriterionGenerator,
    AIInstructionOutputValidationError,
    AITaskSpecParser,
)

DEFAULT_WORKSPACE_ID = "default"
AI_PARSED_SOURCE_TYPES = {"pasted_text", "imported_excel"}
IMPORTED_EXCEL_SOURCE_TYPE = "imported_excel"
OFFICIAL_EXCEL_TEMPLATE_RULES = {
    "1": (
        "delivery_contract_notice",
        (
            ("飞毛腿",),
            ("合同生效", "合同已生效", "合同已成功签署"),
            ("配送",),
        ),
    ),
    "2": (
        "course_live_upgrade",
        (
            ("课程",),
            ("低延迟直播",),
            ("直播",),
        ),
    ),
}

logger = logging.getLogger(__name__)


class TaskSpecParser:
    def parse(self, task: EvaluationTask) -> dict:
        template_key = _official_excel_template_key(task)
        if template_key:
            template = get_builtin_task(template_key)
            if template:
                return deepcopy(template["task_spec"])
        if task.source_type in AI_PARSED_SOURCE_TYPES:
            return AITaskSpecParser().parse(task.raw_instruction)
        template = get_builtin_task(task.builtin_key or "")
        if not template:
            raise DomainError("BUILTIN_TASK_NOT_FOUND", "内置任务不存在", status_code=404)
        return deepcopy(template["task_spec"])


class EvaluationCriterionGenerator:
    def generate(self, task: EvaluationTask, task_spec: TaskSpec) -> list[EvaluationCriterion]:
        if _official_excel_template_key(task):
            return _criteria_from_task_spec(task, task_spec)
        if task.source_type in AI_PARSED_SOURCE_TYPES:
            generated = AIEvaluationCriterionGenerator().generate(
                task_spec.raw_spec,
                task.raw_instruction,
                task_id=task.id,
                source_type=task.source_type,
            )
            return [
                _criterion_from_item(task, task_spec, item)
                for item in generated
            ]

        return _criteria_from_task_spec(task, task_spec)


def _criterion_from_item(
    task: EvaluationTask,
    task_spec: TaskSpec,
    item: dict,
) -> EvaluationCriterion:
    item = attach_check_metadata(item)
    return EvaluationCriterion(
        task_id=task.id,
        task_spec_id=task_spec.id,
        criterion_key=item["criterion_key"],
        name=item["name"],
        category=item["category"],
        description=item["description"],
        required=item["required"],
        score_dimension=item["score_dimension"],
        judge_method=item["judge_method"],
        pass_condition=item["pass_condition"],
        trigger_condition=item.get("trigger_condition"),
        weight=float(item["weight"]),
        severity=item["severity"],
        evidence_required=item["evidence_required"],
    )


class EvaluationTaskService:
    def __init__(self, db: Session):
        self.db = db

    def create(self, payload: EvaluationTaskCreate) -> EvaluationTask:
        if payload.source_type == "builtin":
            template = get_builtin_task(payload.builtin_key or "")
            if not template:
                raise DomainError("BUILTIN_TASK_NOT_FOUND", "内置任务不存在", status_code=404)
            raw_instruction = template["raw_instruction"]
        else:
            raw_instruction = (payload.raw_instruction or "").strip()
            if not raw_instruction:
                raise DomainError(
                    "RAW_INSTRUCTION_REQUIRED",
                    "粘贴文本任务必须提供 raw_instruction",
                    status_code=422,
                )

        task = EvaluationTask(
            name=payload.name,
            source_type=payload.source_type,
            builtin_key=payload.builtin_key if payload.source_type == "builtin" else None,
            raw_instruction=raw_instruction,
            workspace_id=DEFAULT_WORKSPACE_ID,
            status="created",
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def list(
        self,
        *,
        include_archived: bool = False,
        include_test_tasks: bool = False,
        workspace_id: str = DEFAULT_WORKSPACE_ID,
    ) -> list[EvaluationTask]:
        query = select(EvaluationTask).where(EvaluationTask.workspace_id == workspace_id)
        if not include_archived:
            query = query.where(EvaluationTask.archived_at.is_(None))
        if not include_test_tasks:
            query = query.where(~_test_task_name_filter())
        return list(
            self.db.scalars(
                query.order_by(EvaluationTask.created_at.desc())
            )
        )

    def get(self, task_id: str) -> EvaluationTask:
        task = self.db.get(EvaluationTask, task_id)
        if not task or task.workspace_id != DEFAULT_WORKSPACE_ID:
            raise DomainError("TASK_NOT_FOUND", "评测任务不存在", status_code=404)
        return task

    def archive(self, task_id: str) -> EvaluationTask:
        task = self.get(task_id)
        if task.archived_at is None:
            task.archived_at = utc_now()
            self.db.commit()
            self.db.refresh(task)
        return task

    def unarchive(self, task_id: str) -> EvaluationTask:
        task = self.get(task_id)
        if task.archived_at is not None:
            task.archived_at = None
            self.db.commit()
            self.db.refresh(task)
        return task


class TaskSpecService:
    def __init__(self, db: Session):
        self.db = db
        self.task_service = EvaluationTaskService(db)
        self.parser = TaskSpecParser()
        self.criterion_generator = EvaluationCriterionGenerator()

    def generate(self, task_id: str) -> tuple[EvaluationTask, TaskSpec, list[EvaluationCriterion]]:
        task = self.task_service.get(task_id)
        existing = self.get_optional(task_id)
        if existing:
            return task, existing, self.criteria(task_id)

        try:
            parsed = self.parser.parse(task)
        except AIInstructionOutputValidationError as error:
            _log_instruction_generation_failure(task, error)
            raise DomainError(
                "TASK_INSTRUCTION_PARSE_FAILED",
                "任务解析失败，请检查任务指令是否完整。",
                status_code=502,
            ) from error
        except DomainError as error:
            _log_instruction_domain_failure(task, error)
            raise
        task_spec = TaskSpec(
            task_id=task.id,
            version=1,
            role=parsed["role"],
            goal=parsed["goal"],
            flow_nodes=parsed["flow_nodes"],
            knowledge_points=parsed["knowledge_points"],
            constraints=parsed["constraints"],
            fatal_rules=parsed["fatal_rules"],
            ending_conditions=parsed["ending_conditions"],
            raw_spec=parsed,
            status="draft",
            validation_errors=None,
        )
        self.db.add(task_spec)
        self.db.flush()
        try:
            criteria = self.criterion_generator.generate(task, task_spec)
        except AIInstructionOutputValidationError as error:
            self.db.rollback()
            _log_instruction_generation_failure(task, error)
            raise DomainError(
                "TASK_INSTRUCTION_PARSE_FAILED",
                "任务解析失败，请检查任务指令是否完整。",
                status_code=502,
            ) from error
        except DomainError as error:
            self.db.rollback()
            _log_instruction_domain_failure(task, error)
            raise
        self.db.add_all(criteria)
        task.status = "criteria_generated"
        self.db.commit()
        self.db.refresh(task)
        self.db.refresh(task_spec)
        for criterion in criteria:
            self.db.refresh(criterion)
        return task, task_spec, criteria

    def get_optional(self, task_id: str) -> TaskSpec | None:
        return self.db.scalar(
            select(TaskSpec)
            .where(TaskSpec.task_id == task_id)
            .order_by(TaskSpec.version.desc())
            .limit(1)
        )

    def get(self, task_id: str) -> TaskSpec:
        self.task_service.get(task_id)
        task_spec = self.get_optional(task_id)
        if not task_spec:
            raise DomainError("TASK_SPEC_NOT_FOUND", "TaskSpec 尚未生成", status_code=404)
        return task_spec

    def confirm(self, task_id: str) -> TaskSpec:
        task_spec = self.get(task_id)
        task_spec.status = "confirmed"
        task_spec.confirmed_at = utc_now()
        self.db.commit()
        self.db.refresh(task_spec)
        return task_spec

    def criteria(self, task_id: str) -> list[EvaluationCriterion]:
        self.task_service.get(task_id)
        return list(
            self.db.scalars(
                select(EvaluationCriterion)
                .where(EvaluationCriterion.task_id == task_id)
                .order_by(EvaluationCriterion.created_at, EvaluationCriterion.criterion_key)
            )
        )


def _test_task_name_filter():
    normalized_name = func.lower(EvaluationTask.name)
    return or_(
        normalized_name.in_(["z", "zdy", "test", "debug", "smoke"]),
        normalized_name.like("%debug%"),
        normalized_name.like("%smoke%"),
        normalized_name.like("%acceptance%"),
        normalized_name.like("%sprint%"),
        normalized_name.like("%http%"),
    )


def _official_excel_template_key(task: EvaluationTask) -> str | None:
    if task.source_type != IMPORTED_EXCEL_SOURCE_TYPE:
        return None
    match = re.match(r"^Excel任务-(?P<excel_id>.+)$", task.name or "")
    if not match:
        return None
    excel_id = match.group("excel_id").strip()
    rule = OFFICIAL_EXCEL_TEMPLATE_RULES.get(excel_id)
    if not rule:
        return None
    template_key, keyword_groups = rule
    raw_instruction = task.raw_instruction or ""
    if all(any(keyword in raw_instruction for keyword in group) for group in keyword_groups):
        return template_key
    return None


def _criteria_from_task_spec(
    task: EvaluationTask,
    task_spec: TaskSpec,
) -> list[EvaluationCriterion]:
    criteria: list[EvaluationCriterion] = []
    groups = [
        task_spec.flow_nodes,
        task_spec.knowledge_points,
        task_spec.constraints,
        task_spec.fatal_rules,
    ]
    for items in groups:
        for item in items:
            criteria.append(
                _criterion_from_item(
                    task,
                    task_spec,
                    {
                        "criterion_key": item["id"],
                        "name": item["name"],
                        "category": item["category"],
                        "description": item.get("rule") or item["pass_condition"],
                        "required": item["required"],
                        "score_dimension": item["score_dimension"],
                        "judge_method": item["judge_method"],
                        "pass_condition": item["pass_condition"],
                        "trigger_condition": item.get("trigger"),
                        "weight": item["weight"],
                        "severity": item["severity"],
                        "evidence_required": item["evidence_required"],
                    },
                )
            )
    return criteria


def _log_instruction_generation_failure(
    task: EvaluationTask,
    error: AIInstructionOutputValidationError,
) -> None:
    stage = getattr(error, "stage", "instruction_schema_validation_failed")
    summary = getattr(error, "summary", "validation_error")
    logger.warning(
        "task_instruction_generation_failed task_id=%s source_type=%s stage=%s validation_error=%s",
        task.id,
        task.source_type,
        stage,
        summary,
    )


def _log_instruction_domain_failure(task: EvaluationTask, error: DomainError) -> None:
    stage = {
        "MODEL_CONFIG_NOT_CONFIGURED": "model_config_not_configured",
        "MODEL_CONNECTION_TEST_FAILED": "model_connection_failed",
        "MODEL_API_REQUEST_FAILED": "model_connection_failed",
        "MODEL_API_INVALID_RESPONSE": "model_invalid_response",
    }.get(error.code, "task_instruction_domain_failed")
    logger.warning(
        "task_instruction_generation_failed task_id=%s source_type=%s stage=%s error_code=%s validation_error=%s",
        task.id,
        task.source_type,
        stage,
        error.code,
        _sanitize_log_summary(error.message),
    )


def _sanitize_log_summary(message: str, *, limit: int = 160) -> str:
    compact = re.sub(r"\s+", " ", message or "").strip()
    compact = re.sub(r"sk-[A-Za-z0-9_-]+", "[redacted]", compact)
    if len(compact) > limit:
        return f"{compact[:limit]}..."
    return compact
