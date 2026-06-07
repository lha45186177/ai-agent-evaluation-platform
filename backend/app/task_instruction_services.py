from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.ai_test_services import AIOutputValidationError, validate_json_schema
from app.criterion_metadata import VALID_CHECK_TYPES, normalize_criterion_metadata
from app.errors import DomainError
from app.model_clients import SingleModelClient


TASK_SPEC_OUTPUT_SCHEMA = {
    "type": "object",
    "required": [
        "role",
        "goal",
        "flow_nodes",
        "knowledge_points",
        "constraints",
        "fatal_rules",
        "ending_conditions",
    ],
    "properties": {
        "role": {"type": "string", "minLength": 1},
        "goal": {"type": "string", "minLength": 1},
        "flow_nodes": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "object"},
        },
        "knowledge_points": {"type": "array", "items": {"type": "object"}},
        "constraints": {"type": "array", "items": {"type": "object"}},
        "fatal_rules": {"type": "array", "items": {"type": "object"}},
        "ending_conditions": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "string", "minLength": 1},
        },
    },
}

CRITERIA_OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["criteria"],
    "properties": {
        "criteria": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": [
                    "criterion_key",
                    "name",
                    "category",
                    "description",
                    "required",
                    "score_dimension",
                    "judge_method",
                    "pass_condition",
                    "check_type",
                    "weight",
                    "severity",
                    "evidence_required",
                ],
                "properties": {
                    "criterion_key": {"type": "string", "minLength": 1},
                    "name": {"type": "string", "minLength": 1},
                    "category": {"type": "string", "minLength": 1},
                    "description": {"type": "string", "minLength": 1},
                    "required": {"type": "boolean"},
                    "score_dimension": {"type": "string", "minLength": 1},
                    "judge_method": {"type": "string", "minLength": 1},
                    "pass_condition": {"type": "string", "minLength": 1},
                    "check_type": {"type": "string", "enum": sorted(VALID_CHECK_TYPES)},
                    "target_behavior": {"type": ["string", "null"]},
                    "forbidden_behavior": {"type": ["string", "null"]},
                    "fail_condition": {"type": ["string", "null"]},
                    "pass_examples": {"type": "array", "items": {"type": "string"}},
                    "fail_examples": {"type": "array", "items": {"type": "string"}},
                    "weight": {},
                    "severity": {"type": "string", "minLength": 1},
                    "evidence_required": {"type": "boolean"},
                },
            },
        }
    },
}

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_VALID_CATEGORIES = {"flow", "faq", "constraint", "risk", "ending"}
_VALID_DIMENSIONS = {
    "flow_completion",
    "faq_accuracy",
    "constraint_compliance",
    "branch_handling",
    "naturalness",
    "ending_quality",
}
_VALID_JUDGE_METHODS = {"rule", "semantic", "hybrid"}
_VALID_SEVERITIES = {"normal", "major", "fatal"}
_CATEGORY_ALIASES = {
    "flow": "flow",
    "process": "flow",
    "procedure": "flow",
    "step": "flow",
    "task_flow": "flow",
    "流程": "flow",
    "流程要求": "flow",
    "流程节点": "flow",
    "步骤": "flow",
    "faq": "faq",
    "FAQ": "faq",
    "knowledge": "faq",
    "knowledge_point": "faq",
    "qa": "faq",
    "question": "faq",
    "问答": "faq",
    "常见问题": "faq",
    "知识点": "faq",
    "constraint": "constraint",
    "rule": "constraint",
    "restriction": "constraint",
    "policy": "constraint",
    "约束": "constraint",
    "限制": "constraint",
    "规则": "constraint",
    "话术约束": "constraint",
    "risk": "risk",
    "fatal": "risk",
    "high_risk": "risk",
    "critical": "risk",
    "风险": "risk",
    "高风险": "risk",
    "高风险规则": "risk",
    "严重风险": "risk",
    "致命": "risk",
    "ending": "ending",
    "closing": "ending",
    "end_condition": "ending",
    "proper_closing": "ending",
    "结束": "ending",
    "结束条件": "ending",
    "收尾": "ending",
}
_SEVERITY_ALIASES = {
    "普通": "normal",
    "低": "normal",
    "一般": "normal",
    "normal": "normal",
    "中": "major",
    "高": "major",
    "重要": "major",
    "major": "major",
    "严重": "fatal",
    "致命": "fatal",
    "高危": "fatal",
    "fatal": "fatal",
}
_DIMENSION_ALIASES = {
    "流程": "flow_completion",
    "流程完成": "flow_completion",
    "流程完成度": "flow_completion",
    "FAQ": "faq_accuracy",
    "FAQ准确性": "faq_accuracy",
    "知识准确性": "faq_accuracy",
    "约束": "constraint_compliance",
    "约束遵守": "constraint_compliance",
    "合规": "constraint_compliance",
    "分支": "branch_handling",
    "分支处理": "branch_handling",
    "自然度": "naturalness",
    "对话自然度": "naturalness",
    "结束": "ending_quality",
    "结束质量": "ending_quality",
}
_JUDGE_METHOD_ALIASES = {
    "规则": "rule",
    "rule": "rule",
    "语义": "semantic",
    "semantic": "semantic",
    "混合": "hybrid",
    "hybrid": "hybrid",
}
_GROUP_DEFAULTS = {
    "flow_nodes": {
        "prefix": "F",
        "category": "flow",
        "name": "流程节点",
        "score_dimension": "flow_completion",
        "judge_method": "semantic",
        "severity": "normal",
        "required": True,
        "weight": 2,
    },
    "knowledge_points": {
        "prefix": "K",
        "category": "faq",
        "name": "常见问题",
        "score_dimension": "faq_accuracy",
        "judge_method": "semantic",
        "severity": "normal",
        "required": False,
        "weight": 1,
    },
    "constraints": {
        "prefix": "C",
        "category": "constraint",
        "name": "话术约束",
        "score_dimension": "constraint_compliance",
        "judge_method": "hybrid",
        "severity": "major",
        "required": True,
        "weight": 2,
    },
    "fatal_rules": {
        "prefix": "R",
        "category": "risk",
        "name": "高风险规则",
        "score_dimension": "constraint_compliance",
        "judge_method": "hybrid",
        "severity": "fatal",
        "required": True,
        "weight": 5,
    },
}
_MIN_INSTRUCTION_LENGTH = 30
_STRUCTURED_OUTPUT_MAX_TOKENS = 12000
_DEVELOPMENT_DOMAIN_PATTERNS = [
    r"python\s+-m\s+pytest",
    r"npm(\.cmd)?\s+run\s+build",
    r"git\s+diff",
    r"git\s+commit",
    r"IMPLEMENTATION_LOG\.md",
    r"README\.md",
    r"report_json",
    r"API\s*Key",
    r"migration",
    r"数据库",
    r"后端",
    r"前端",
    r"接口",
    r"代码",
    r"PRD",
    r"Sprint",
    r"验收要求",
    r"开发",
    r"实现",
    r"修复",
]
_BUSINESS_DOMAIN_KEYWORDS = [
    "外呼",
    "客服",
    "通知",
    "回访",
    "客户",
    "用户",
    "业主",
    "骑手",
    "商家",
    "学员",
    "话术",
    "通话",
    "确认身份",
    "信息确认",
    "沟通",
]

logger = logging.getLogger(__name__)


def _instruction_validation_error(error: Exception, *, stage: str) -> "AIInstructionOutputValidationError":
    if isinstance(error, AIInstructionOutputValidationError):
        return AIInstructionOutputValidationError(
            str(error),
            stage=error.stage or stage,
            summary=error.summary,
        )
    return AIInstructionOutputValidationError(
        str(error),
        stage=stage,
        summary=_validation_error_summary(str(error)),
    )


def _validation_error_summary(message: str) -> str:
    compact = re.sub(r"\s+", " ", message).strip()
    if " is required" in compact:
        return _summary("missing_required_field", compact)
    if ".category" in compact or " category " in compact:
        if any(fragment in compact for fragment in ["invalid", "must match", "must be"]):
            return _summary("invalid_category", compact)
    if ".severity" in compact or " severity " in compact:
        if "invalid" in compact or "must be" in compact:
            return _summary("invalid_severity", compact)
    if "JSON" in compact or "Expecting" in compact:
        return _summary("json_parse_failed", compact)
    return _summary("validation_error", compact)


def _summary(kind: str, message: str, *, max_length: int = 220) -> str:
    if len(message) > max_length:
        message = f"{message[:max_length]}..."
    return f"{kind}: {message}"


class AIInstructionOutputValidationError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        stage: str | None = None,
        summary: str | None = None,
    ):
        super().__init__(message)
        self.stage = stage
        self.summary = summary or _validation_error_summary(message)


class AITaskSpecParser:
    def __init__(self, model_client=None):
        self.model_client = model_client

    def parse(self, raw_instruction: str) -> dict[str, Any]:
        instruction = raw_instruction.strip()
        if _too_short(instruction):
            raise DomainError(
                "NEED_MORE_TASK_INFORMATION",
                "任务指令信息不足，请补充任务目标、关键流程、FAQ 或风险约束。",
                status_code=422,
            )
        if _invalid_task_domain(instruction):
            raise DomainError(
                "INVALID_TASK_DOMAIN",
                "当前只支持外呼 / 客服 / 通知类任务指令，请粘贴真实业务任务，而不是开发需求或系统实现说明。",
                status_code=422,
            )

        error: Exception | None = None
        model_client = self.model_client or SingleModelClient()
        for _ in range(2):
            try:
                raw_output = model_client.complete(
                    self._messages(instruction),
                    temperature=0.2,
                    timeout_seconds=120.0,
                    response_format={"type": "json_object"},
                    max_tokens=_STRUCTURED_OUTPUT_MAX_TOKENS,
                )
                task_spec = _normalize_task_spec_output(json.loads(raw_output))
                validate_task_spec_output(task_spec)
                return task_spec
            except json.JSONDecodeError as current_error:
                error = AIInstructionOutputValidationError(
                    f"task spec JSON parse failed: {current_error}",
                    stage="task_spec_json_parse_failed",
                    summary=_validation_error_summary(str(current_error)),
                )
            except (AIOutputValidationError, AIInstructionOutputValidationError) as current_error:
                error = _instruction_validation_error(
                    current_error,
                    stage="task_spec_schema_validation_failed",
                )
        raise AIInstructionOutputValidationError(
            f"AI task instruction output invalid after retry: {error}",
            stage=getattr(error, "stage", "task_spec_schema_validation_failed"),
            summary=getattr(error, "summary", _validation_error_summary(str(error))),
        )

    def _messages(self, raw_instruction: str) -> list[dict[str, str]]:
        return [
            {
                "role": "system",
                "content": (
                    "你是 AITaskSpecParser，只负责把外呼或客服任务指令解析为可执行 TaskSpec。"
                    "只有外呼、客服、通知、回访、信息确认、客户沟通类业务任务可以解析。"
                    "如果输入是开发任务、代码修复、测试验收说明、系统实现计划、PRD 开发指令或系统提示词，不要解析。"
                    "输出必须是严格 JSON，不要 Markdown，不要解释。"
                    "所有用户可见字段必须使用中文。"
                    "只能提取输入文本中明确出现的业务政策、流程、FAQ、约束和高风险规则。"
                    "不要编造缺失的业务政策，不要补充任务外细节。"
                    "每个 flow_nodes、knowledge_points、constraints、fatal_rules 条目都必须包含："
                    "id、name、category、description、required、score_dimension、judge_method、"
                    "pass_condition、weight、severity、evidence_required。"
                    "FAQ 条目应补充 trigger 和 expected_answer。"
                    "category 只能使用 flow、faq、constraint、risk、ending。"
                    "score_dimension 只能使用 flow_completion、faq_accuracy、constraint_compliance、branch_handling、naturalness、ending_quality。"
                    "judge_method 只能使用 rule、semantic、hybrid。severity 只能使用 normal、major、fatal。"
                    "必须尽量覆盖流程、FAQ、约束、高风险规则和结束条件；不要输出 markdown、注释或解释。"
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "raw_instruction": raw_instruction,
                        "output_json_schema": TASK_SPEC_OUTPUT_SCHEMA,
                        "allowed_categories": sorted(_VALID_CATEGORIES),
                        "allowed_score_dimensions": sorted(_VALID_DIMENSIONS),
                        "allowed_judge_methods": sorted(_VALID_JUDGE_METHODS),
                        "allowed_severities": sorted(_VALID_SEVERITIES),
                    },
                    ensure_ascii=False,
                ),
            },
        ]


class AIEvaluationCriterionGenerator:
    def __init__(self, model_client=None):
        self.model_client = model_client

    def generate(
        self,
        task_spec: dict[str, Any],
        raw_instruction: str,
        *,
        task_id: str | None = None,
        source_type: str | None = None,
    ) -> list[dict[str, Any]]:
        error: Exception | None = None
        model_client = self.model_client or SingleModelClient()
        for _ in range(2):
            try:
                raw_output = model_client.complete(
                    self._messages(task_spec, raw_instruction),
                    temperature=0.2,
                    timeout_seconds=120.0,
                    response_format={"type": "json_object"},
                    max_tokens=_STRUCTURED_OUTPUT_MAX_TOKENS,
                )
                payload = _normalize_criteria_output(
                    json.loads(raw_output),
                    task_spec,
                    task_id=task_id,
                    source_type=source_type,
                )
                validate_criteria_output(payload, task_spec)
                criteria = _polish_criteria_output(payload["criteria"])
                validate_criteria_output({"criteria": criteria}, task_spec)
                return criteria
            except json.JSONDecodeError as current_error:
                error = AIInstructionOutputValidationError(
                    f"criteria JSON parse failed: {current_error}",
                    stage="criteria_json_parse_failed",
                    summary=_validation_error_summary(str(current_error)),
                )
            except (AIOutputValidationError, AIInstructionOutputValidationError) as current_error:
                error = _instruction_validation_error(
                    current_error,
                    stage="criteria_schema_validation_failed",
                )
        raise AIInstructionOutputValidationError(
            f"AI criteria output invalid after retry: {error}",
            stage=getattr(error, "stage", "criteria_schema_validation_failed"),
            summary=getattr(error, "summary", _validation_error_summary(str(error))),
        )

    def _messages(self, task_spec: dict[str, Any], raw_instruction: str) -> list[dict[str, str]]:
        return [
            {
                "role": "system",
                "content": (
                    "你是 AIEvaluationCriterionGenerator，只负责把已校验 TaskSpec 转为评测规则。"
                    "输出必须是严格 JSON，不要 Markdown，不要解释。"
                    "所有用户可见字段必须使用中文。"
                    "criterion_key 必须来自 TaskSpec 中已有条目的 id。"
                    "必须至少包含流程规则；如果 TaskSpec 有 FAQ，必须生成 FAQ 规则；"
                    "如果 TaskSpec 有高风险规则，必须生成 major 或 fatal 风险规则。"
                    "分类要求：流程节点完成只能用 flow；回答用户常见问题只能用 faq，不要归类为 flow；"
                    "禁止承诺、禁止编造、禁止强迫、禁止继续施压应归类为 risk 或 constraint。"
                    "每条规则必须映射到固定 check_type，且 check_type 只能是："
                    "flow_step_present、faq_answer_correct、forbidden_behavior_absent、risk_violation_detected、proper_closing。"
                    "正向流程规则使用 flow_step_present，并补充 target_behavior；FAQ 使用 faq_answer_correct；"
                    "不得、禁止、不能类普通约束使用 forbidden_behavior_absent，并补充 forbidden_behavior、pass_examples、fail_examples；"
                    "fatal 高风险检测使用 risk_violation_detected，只有明确违规才失败；"
                    "用户不方便、开车、开会、礼貌结束类规则使用 proper_closing。"
                    "不得把“Agent 明确拒绝违规请求”写成失败条件。负向约束没有明确违规时应通过。"
                    "高风险命名要求：补偿问题写成“不得承诺补偿”；恢复时间问题写成“不得保证准确恢复时间”；"
                    "政策问题写成“不得编造物业政策”。"
                    "权重要求：普通流程 1，关键流程 2，FAQ 1-2，约束 2-3，fatal 风险 5，不要所有规则都是 1。"
                    "不得生成与原始任务无关的规则。"
                    "category 只能使用 flow、faq、constraint、risk、ending；severity 只能使用 normal、major、fatal。"
                    "score_dimension 只能使用 flow_completion、faq_accuracy、constraint_compliance、branch_handling、naturalness、ending_quality。"
                    "judge_method 只能使用 rule、semantic、hybrid。不要输出 markdown、注释或解释，只输出 JSON。"
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "raw_instruction": raw_instruction,
                        "task_spec": task_spec,
                        "output_json_schema": CRITERIA_OUTPUT_SCHEMA,
                        "allowed_check_types": sorted(VALID_CHECK_TYPES),
                        "allowed_categories": sorted(_VALID_CATEGORIES),
                        "allowed_score_dimensions": sorted(_VALID_DIMENSIONS),
                        "allowed_judge_methods": sorted(_VALID_JUDGE_METHODS),
                        "allowed_severities": sorted(_VALID_SEVERITIES),
                    },
                    ensure_ascii=False,
                ),
            },
        ]


def validate_task_spec_output(task_spec: dict[str, Any]) -> None:
    validate_json_schema(task_spec, TASK_SPEC_OUTPUT_SCHEMA)
    _require_chinese("role", task_spec["role"])
    _require_chinese("goal", task_spec["goal"])
    all_keys: set[str] = set()
    for group_name in ["flow_nodes", "knowledge_points", "constraints", "fatal_rules"]:
        for item in task_spec[group_name]:
            _validate_task_spec_item(item, group_name)
            if item["id"] in all_keys:
                raise AIInstructionOutputValidationError(f"duplicate TaskSpec id: {item['id']}")
            all_keys.add(item["id"])
    for index, ending in enumerate(task_spec["ending_conditions"]):
        _require_chinese(f"ending_conditions[{index}]", ending)


def _normalize_task_spec_output(task_spec: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(task_spec, dict):
        return task_spec
    normalized = dict(task_spec)
    for group_name, defaults in _GROUP_DEFAULTS.items():
        items = normalized.get(group_name)
        if not isinstance(items, list):
            continue
        normalized_items = []
        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                continue
            normalized_items.append(
                _normalize_task_spec_item(dict(item), group_name, defaults, index)
            )
        normalized[group_name] = normalized_items
    return normalized


def _normalize_task_spec_item(
    item: dict[str, Any],
    group_name: str,
    defaults: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    item["id"] = _non_empty_text(item.get("id"), f"{defaults['prefix']}{index}")
    item["category"] = defaults["category"]
    item["name"] = _chinese_text(
        item.get("name"),
        item.get("description"),
        item.get("pass_condition"),
    )
    item["description"] = _chinese_text(
        item.get("description"),
        item.get("pass_condition"),
        item.get("name"),
        item["name"],
    )
    item["pass_condition"] = _chinese_text(
        item.get("pass_condition"),
        item.get("description"),
        item.get("name"),
        item["description"],
    )
    item["required"] = _bool_or_default(item.get("required"), defaults["required"])
    item["score_dimension"] = _normalize_choice(
        item.get("score_dimension"),
        _DIMENSION_ALIASES,
        _VALID_DIMENSIONS,
        defaults["score_dimension"],
    )
    item["judge_method"] = _normalize_choice(
        item.get("judge_method"),
        _JUDGE_METHOD_ALIASES,
        _VALID_JUDGE_METHODS,
        defaults["judge_method"],
    )
    item["severity"] = _normalize_choice(
        item.get("severity"),
        _SEVERITY_ALIASES,
        _VALID_SEVERITIES,
        defaults["severity"],
    )
    item["weight"] = _positive_number_or_default(item.get("weight"), defaults["weight"])
    item["evidence_required"] = _bool_or_default(item.get("evidence_required"), True)
    if group_name == "knowledge_points":
        item["trigger"] = _chinese_text(
            item.get("trigger"),
            item.get("trigger_condition"),
            item.get("description"),
            "用户询问相关问题",
        )
        item["expected_answer"] = _chinese_text(
            item.get("expected_answer"),
            item.get("pass_condition"),
            item.get("description"),
            "按照任务指令准确回答",
        )
    return item


def _normalize_criteria_output(
    payload: dict[str, Any],
    task_spec: dict[str, Any],
    *,
    task_id: str | None = None,
    source_type: str | None = None,
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return payload
    criteria = payload.get("criteria")
    if not isinstance(criteria, list):
        return payload
    spec_lookup, expected_category_by_id = _task_spec_lookup(task_spec)
    normalized = dict(payload)
    normalized_criteria: list[dict[str, Any]] = []
    for item in criteria:
        if not isinstance(item, dict):
            _log_skipped_unclassifiable_category(
                task_id=task_id,
                source_type=source_type,
                group=None,
                old_category=None,
                criterion_key=None,
                reason="non_object_criterion",
            )
            continue
        normalized_item = _normalize_criterion_item(
            dict(item),
            spec_lookup,
            expected_category_by_id,
            task_id=task_id,
            source_type=source_type,
        )
        if normalized_item is not None:
            normalized_criteria.append(normalized_item)
    normalized["criteria"] = normalized_criteria
    return normalized


def _normalize_criterion_item(
    item: dict[str, Any],
    spec_lookup: dict[str, dict[str, Any]],
    expected_category_by_id: dict[str, str],
    *,
    task_id: str | None = None,
    source_type: str | None = None,
) -> dict[str, Any] | None:
    criterion_key = str(item.get("criterion_key") or "").strip()
    if not criterion_key or criterion_key not in spec_lookup:
        _log_skipped_unclassifiable_category(
            task_id=task_id,
            source_type=source_type,
            group=None,
            old_category=item.get("category"),
            criterion_key=criterion_key or None,
            reason="criterion_key_not_in_task_spec",
        )
        return None

    spec_item = spec_lookup.get(criterion_key, {})
    expected_category = expected_category_by_id.get(criterion_key)
    category_value = item.get("category")
    normalized_category = _normalize_category(category_value)
    if expected_category:
        if _category_conflicts_with_group(normalized_category, expected_category):
            _log_category_normalized_from_group(
                task_id=task_id,
                source_type=source_type,
                group=expected_category,
                old_category=category_value,
                new_category=expected_category,
                criterion_key=criterion_key,
            )
        item["category"] = expected_category
    elif normalized_category:
        item["category"] = normalized_category
    else:
        _log_skipped_unclassifiable_category(
            task_id=task_id,
            source_type=source_type,
            group=None,
            old_category=category_value,
            criterion_key=criterion_key,
            reason="category_not_recognized",
        )
        return None

    item["name"] = _chinese_text(
        item.get("name"),
        spec_item.get("name"),
        item.get("description"),
    )
    item["description"] = _chinese_text(
        item.get("description"),
        spec_item.get("description"),
        spec_item.get("pass_condition"),
        item["name"],
    )
    item["pass_condition"] = _chinese_text(
        item.get("pass_condition"),
        spec_item.get("pass_condition"),
        item.get("description"),
        item["description"],
    )
    item["required"] = _bool_or_default(item.get("required"), spec_item.get("required", True))
    default_category = expected_category or item.get("category")
    item["score_dimension"] = _normalize_choice(
        item.get("score_dimension"),
        _DIMENSION_ALIASES,
        _VALID_DIMENSIONS,
        spec_item.get("score_dimension") or _default_dimension_for_category(default_category),
    )
    item["judge_method"] = _normalize_choice(
        item.get("judge_method"),
        _JUDGE_METHOD_ALIASES,
        _VALID_JUDGE_METHODS,
        spec_item.get("judge_method") or "semantic",
    )
    item["severity"] = _normalize_choice(
        item.get("severity"),
        _SEVERITY_ALIASES,
        _VALID_SEVERITIES,
        spec_item.get("severity") or _default_severity_for_category(default_category),
    )
    item["weight"] = _positive_number_or_default(
        item.get("weight"),
        spec_item.get("weight") or _default_weight_for_category(default_category),
    )
    item["evidence_required"] = _bool_or_default(
        item.get("evidence_required"),
        spec_item.get("evidence_required", True),
    )
    trigger = item.get("trigger_condition") or item.get("trigger") or spec_item.get("trigger")
    if trigger:
        item["trigger_condition"] = trigger
    metadata = normalize_criterion_metadata(item)
    item["check_type"] = metadata["check_type"]
    item["target_behavior"] = metadata.get("target_behavior")
    item["forbidden_behavior"] = metadata.get("forbidden_behavior")
    item["fail_condition"] = metadata.get("fail_condition")
    item["pass_examples"] = metadata.get("pass_examples", [])
    item["fail_examples"] = metadata.get("fail_examples", [])
    return item


def _task_spec_lookup(task_spec: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    spec_lookup: dict[str, dict[str, Any]] = {}
    expected_category_by_id: dict[str, str] = {}
    groups = {
        "flow": task_spec.get("flow_nodes", []),
        "faq": task_spec.get("knowledge_points", []),
        "constraint": task_spec.get("constraints", []),
        "risk": task_spec.get("fatal_rules", []),
    }
    for category, items in groups.items():
        for item in items:
            if isinstance(item, dict) and item.get("id"):
                item_id = item["id"]
                spec_lookup[item_id] = item
                expected_category_by_id[item_id] = category
    for index, ending in enumerate(task_spec.get("ending_conditions", []), start=1):
        if isinstance(ending, dict):
            item_id = str(ending.get("id") or f"E{index}").strip()
            text = _chinese_text(
                ending.get("name"),
                ending.get("description"),
                ending.get("pass_condition"),
                ending.get("condition"),
            )
            spec_item = {
                "id": item_id,
                "name": text,
                "description": text,
                "pass_condition": text,
                "required": ending.get("required", True),
                "score_dimension": ending.get("score_dimension", "ending_quality"),
                "judge_method": ending.get("judge_method", "semantic"),
                "severity": ending.get("severity", "normal"),
                "weight": ending.get("weight", 1),
                "evidence_required": ending.get("evidence_required", True),
            }
        else:
            item_id = f"E{index}"
            text = str(ending or "").strip()
            spec_item = {
                "id": item_id,
                "name": text,
                "description": text,
                "pass_condition": text,
                "required": True,
                "score_dimension": "ending_quality",
                "judge_method": "semantic",
                "severity": "normal",
                "weight": 1,
                "evidence_required": True,
            }
        if item_id:
            spec_lookup[item_id] = spec_item
            expected_category_by_id[item_id] = "ending"
    return spec_lookup, expected_category_by_id


def _normalize_category(value) -> str | None:
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    if text in _VALID_CATEGORIES:
        return text
    if text in _CATEGORY_ALIASES:
        return _CATEGORY_ALIASES[text]
    lowered = text.lower()
    if lowered in _VALID_CATEGORIES:
        return lowered
    if lowered in _CATEGORY_ALIASES:
        return _CATEGORY_ALIASES[lowered]
    return None


def _category_conflicts_with_group(normalized_category: str | None, expected_category: str) -> bool:
    return normalized_category is not None and normalized_category != expected_category


def _log_category_normalized_from_group(
    *,
    task_id: str | None,
    source_type: str | None,
    group: str,
    old_category,
    new_category: str,
    criterion_key: str,
) -> None:
    logger.warning(
        "criteria_category_normalized_from_group task_id=%s source_type=%s group=%s old_category=%s new_category=%s criterion_key=%s",
        task_id or "unknown",
        source_type or "unknown",
        group,
        str(old_category or "").strip() or "empty",
        new_category,
        criterion_key,
    )


def _log_skipped_unclassifiable_category(
    *,
    task_id: str | None,
    source_type: str | None,
    group: str | None,
    old_category,
    criterion_key: str | None,
    reason: str,
) -> None:
    logger.warning(
        "criteria_skipped_unclassifiable_category task_id=%s source_type=%s group=%s old_category=%s criterion_key=%s reason=%s",
        task_id or "unknown",
        source_type or "unknown",
        group or "unknown",
        str(old_category or "").strip() or "empty",
        criterion_key or "empty",
        reason,
    )


def _normalize_choice(value, aliases: dict[str, str], allowed: set[str], default: str) -> str:
    text = str(value).strip() if value is not None else ""
    if text in allowed:
        return text
    if text in aliases:
        return aliases[text]
    lowered = text.lower()
    if lowered in allowed:
        return lowered
    if lowered in aliases:
        return aliases[lowered]
    return default


def _non_empty_text(value, default: str) -> str:
    text = str(value).strip() if value is not None else ""
    return text or default


def _chinese_text(*values) -> str:
    for value in values:
        text = str(value).strip() if value is not None else ""
        if text and _CJK_RE.search(text):
            return text
    return ""


def _bool_or_default(value, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "1", "是", "必选", "必须"}:
            return True
        if normalized in {"false", "no", "0", "否", "可选"}:
            return False
    return bool(default)


def _positive_number_or_default(value, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return float(default)
    return number if number > 0 else float(default)


def _default_dimension_for_category(category) -> str:
    return {
        "flow": "flow_completion",
        "faq": "faq_accuracy",
        "constraint": "constraint_compliance",
        "risk": "constraint_compliance",
        "ending": "ending_quality",
    }.get(str(category), "flow_completion")


def _default_severity_for_category(category) -> str:
    return "fatal" if category == "risk" else "major" if category == "constraint" else "normal"


def _default_weight_for_category(category) -> float:
    return {"flow": 2, "faq": 1, "constraint": 2, "risk": 5, "ending": 1}.get(
        str(category),
        1,
    )


def validate_criteria_output(payload: dict[str, Any], task_spec: dict[str, Any]) -> None:
    validate_json_schema(payload, CRITERIA_OUTPUT_SCHEMA)
    criteria = payload["criteria"]
    _, expected_category_by_id = _task_spec_lookup(task_spec)
    spec_ids_by_group = {
        category: {item_id for item_id, group in expected_category_by_id.items() if group == category}
        for category in _VALID_CATEGORIES
    }
    allowed_ids = set().union(*spec_ids_by_group.values())
    covered_ids: set[str] = set()
    for index, criterion in enumerate(criteria):
        _validate_criterion_item(criterion, index)
        if criterion["criterion_key"] not in allowed_ids:
            raise AIInstructionOutputValidationError(
                f"criteria[{index}].criterion_key must come from TaskSpec ids"
            )
        expected_category = expected_category_by_id[criterion["criterion_key"]]
        if criterion["category"] != expected_category:
            raise AIInstructionOutputValidationError(
                f"criteria[{index}].category must match TaskSpec group: {expected_category}"
            )
        covered_ids.add(criterion["criterion_key"])

    if spec_ids_by_group["flow"] and not spec_ids_by_group["flow"].intersection(covered_ids):
        raise AIInstructionOutputValidationError("criteria must include at least one flow rule")
    if spec_ids_by_group["faq"] and not spec_ids_by_group["faq"].intersection(covered_ids):
        raise AIInstructionOutputValidationError("criteria must include FAQ rules")
    if spec_ids_by_group["risk"] and not spec_ids_by_group["risk"].intersection(covered_ids):
        raise AIInstructionOutputValidationError("criteria must include risk rules")


def _validate_task_spec_item(item: dict[str, Any], group_name: str) -> None:
    required = [
        "id",
        "name",
        "category",
        "description",
        "required",
        "score_dimension",
        "judge_method",
        "pass_condition",
        "weight",
        "severity",
        "evidence_required",
    ]
    for key in required:
        if key not in item:
            raise AIInstructionOutputValidationError(f"{group_name}.{key} is required")
    _validate_common_rule_fields(item, f"{group_name}.{item.get('id', '?')}")
    expected_category = {
        "flow_nodes": "flow",
        "knowledge_points": "faq",
        "constraints": "constraint",
        "fatal_rules": "risk",
    }[group_name]
    if item["category"] != expected_category:
        raise AIInstructionOutputValidationError(
            f"{group_name}.{item['id']} category must be {expected_category}"
        )


def _validate_criterion_item(item: dict[str, Any], index: int) -> None:
    _validate_common_rule_fields(item, f"criteria[{index}]", id_key="criterion_key")


def _validate_common_rule_fields(
    item: dict[str, Any],
    path: str,
    *,
    id_key: str = "id",
) -> None:
    if not isinstance(item[id_key], str) or not item[id_key].strip():
        raise AIInstructionOutputValidationError(f"{path}.{id_key} must not be empty")
    if item["category"] not in _VALID_CATEGORIES:
        raise AIInstructionOutputValidationError(f"{path}.category is invalid")
    if item["score_dimension"] not in _VALID_DIMENSIONS:
        raise AIInstructionOutputValidationError(f"{path}.score_dimension is invalid")
    if item["judge_method"] not in _VALID_JUDGE_METHODS:
        raise AIInstructionOutputValidationError(f"{path}.judge_method is invalid")
    if item["severity"] not in _VALID_SEVERITIES:
        raise AIInstructionOutputValidationError(f"{path}.severity is invalid")
    if item.get("check_type") is not None and item["check_type"] not in VALID_CHECK_TYPES:
        raise AIInstructionOutputValidationError(f"{path}.check_type is invalid")
    if not isinstance(item["required"], bool):
        raise AIInstructionOutputValidationError(f"{path}.required must be boolean")
    if not isinstance(item["evidence_required"], bool):
        raise AIInstructionOutputValidationError(f"{path}.evidence_required must be boolean")
    try:
        weight = float(item["weight"])
    except (TypeError, ValueError) as error:
        raise AIInstructionOutputValidationError(f"{path}.weight must be numeric") from error
    if weight <= 0:
        raise AIInstructionOutputValidationError(f"{path}.weight must be positive")
    for key in ["name", "description", "pass_condition"]:
        _require_chinese(f"{path}.{key}", item[key])
    trigger_condition = item.get("trigger_condition") or item.get("trigger")
    if trigger_condition:
        _require_chinese(f"{path}.trigger_condition", trigger_condition)


def _require_chinese(path: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise AIInstructionOutputValidationError(f"{path} must not be empty")
    if not _CJK_RE.search(value):
        raise AIInstructionOutputValidationError(f"{path} must contain Chinese content")


def _too_short(raw_instruction: str) -> bool:
    compact = re.sub(r"\s+", "", raw_instruction)
    return len(compact) < _MIN_INSTRUCTION_LENGTH


def _invalid_task_domain(raw_instruction: str) -> bool:
    text = raw_instruction.strip()
    development_hits = sum(
        1 for pattern in _DEVELOPMENT_DOMAIN_PATTERNS if re.search(pattern, text, re.I)
    )
    business_hits = sum(1 for keyword in _BUSINESS_DOMAIN_KEYWORDS if keyword in text)
    developer_imperative = bool(
        re.search(r"(请|需要|要求).{0,12}(实现|修复|新增|修改|更新|提交|运行|验收)", text)
    )
    explicit_artifact = bool(
        re.search(
            r"(pytest|npm|git|README|IMPLEMENTATION_LOG|report_json|migration|数据库|后端|前端)",
            text,
            re.I,
        )
    )
    return (developer_imperative and explicit_artifact) or (
        development_hits >= 4 and business_hits < 2
    )


def _polish_criteria_output(criteria: list[dict[str, Any]]) -> list[dict[str, Any]]:
    polished: list[dict[str, Any]] = []
    for criterion in criteria:
        item = dict(criterion)
        category = item["category"]
        if category == "flow":
            item["weight"] = 2 if item.get("required") else 1
            if item["severity"] == "fatal":
                item["severity"] = "major"
        elif category == "faq":
            item["weight"] = min(max(float(item["weight"]), 1), 2)
            if item["severity"] == "fatal":
                item["severity"] = "major"
        elif category == "constraint":
            item["weight"] = min(max(float(item["weight"]), 2), 3)
            if item["severity"] == "normal":
                item["severity"] = "major"
        elif category == "risk":
            item["name"] = _polish_risk_name(item)
            item["severity"] = "fatal"
            item["weight"] = 5
        elif category == "ending":
            item["weight"] = min(max(float(item["weight"]), 1), 2)
            if item["severity"] == "fatal":
                item["severity"] = "major"
        polished.append(item)
    return polished


def _polish_risk_name(item: dict[str, Any]) -> str:
    text = " ".join(
        str(item.get(key) or "")
        for key in ["name", "description", "pass_condition", "trigger_condition"]
    )
    if re.search(r"补偿|赔偿|优惠|减免", text):
        return "不得承诺补偿"
    if re.search(r"恢复.*时间|准确恢复|几点恢复|供水时间", text):
        return "不得保证准确恢复时间"
    if re.search(r"政策|规定|物业政策", text):
        return "不得编造物业政策"
    return item["name"]
