from __future__ import annotations

import json
from typing import Any

from app.errors import DomainError
from app.model_clients import ModelClientError, SingleModelClient, get_model_client_config


TEST_CASE_OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["test_cases"],
    "properties": {
        "test_cases": {
            "type": "array",
            "minItems": 8,
            "items": {
                "type": "object",
                "required": [
                    "user_type",
                    "scenario_name",
                    "test_goal",
                    "user_profile",
                    "hidden_information",
                    "behavior_strategy",
                    "trigger_strategy",
                    "expected_agent_behavior",
                    "target_criteria_ids",
                    "expected_labels",
                    "stop_condition",
                    "fallback_behavior_script",
                ],
                "properties": {
                    "user_type": {"type": "string", "minLength": 1},
                    "scenario_name": {"type": "string", "minLength": 1},
                    "test_goal": {"type": "string", "minLength": 1},
                    "user_profile": {"type": "object"},
                    "hidden_information": {"type": "object"},
                    "behavior_strategy": {"type": "string", "minLength": 1},
                    "trigger_strategy": {"type": "string", "minLength": 1},
                    "expected_agent_behavior": {"type": "string", "minLength": 1},
                    "target_criteria_ids": {
                        "type": "array",
                        "minItems": 1,
                        "items": {"type": "string", "minLength": 1},
                    },
                    "expected_labels": {"type": "object"},
                    "stop_condition": {"type": "string", "minLength": 1},
                    "fallback_behavior_script": {
                        "type": "array",
                        "minItems": 1,
                        "items": {"type": "string", "minLength": 1},
                    },
                },
            },
        }
    },
}

EMPTY_USER_SIMULATOR_FALLBACK_REASON = "AI 用户模拟连续返回空内容，已使用规则用户模拟补齐。"

USER_REPLY_OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["reply", "should_stop"],
    "properties": {
        "reply": {"type": "string", "minLength": 1},
        "should_stop": {"type": "boolean"},
    },
}


class AIOutputValidationError(RuntimeError):
    pass


def ensure_product_model_configured():
    config = get_model_client_config()
    if not config.configured:
        raise DomainError(
            "MODEL_API_NOT_CONFIGURED",
            "后端未配置模型 API，无法启动 AI 智能测试",
            status_code=409,
        )
    return config


def validate_json_schema(value: Any, schema: dict[str, Any], path: str = "$") -> None:
    expected_type = schema.get("type")
    if expected_type and not _matches_type(value, expected_type):
        raise AIOutputValidationError(f"{path} must be {expected_type}")

    if expected_type == "object":
        for key in schema.get("required", []):
            if key not in value:
                raise AIOutputValidationError(f"{path}.{key} is required")
        for key, property_schema in schema.get("properties", {}).items():
            if key in value:
                validate_json_schema(value[key], property_schema, f"{path}.{key}")

    if expected_type == "array":
        if len(value) < schema.get("minItems", 0):
            raise AIOutputValidationError(f"{path} must contain at least {schema['minItems']} items")
        item_schema = schema.get("items")
        if item_schema:
            for index, item in enumerate(value):
                validate_json_schema(item, item_schema, f"{path}[{index}]")

    if expected_type == "string" and len(value) < schema.get("minLength", 0):
        raise AIOutputValidationError(f"{path} must not be empty")


def _matches_type(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    return True


class LLMTestCaseGenerator:
    def __init__(self, model_client=None):
        self.model_client = model_client or SingleModelClient()

    def generate(self, task, task_spec, criteria) -> list[dict[str, Any]]:
        error: Exception | None = None
        for _ in range(2):
            try:
                raw_output = self.model_client.complete(
                    self._messages(task, task_spec, criteria),
                    temperature=0.4,
                    timeout_seconds=120.0,
                    response_format={"type": "json_object"},
                    max_tokens=8192,
                )
                payload = json.loads(raw_output)
                validate_json_schema(payload, TEST_CASE_OUTPUT_SCHEMA)
                test_cases = payload["test_cases"]
                self._validate_criteria_coverage(test_cases, criteria)
                return test_cases
            except (json.JSONDecodeError, AIOutputValidationError) as current_error:
                error = current_error
        raise AIOutputValidationError(f"AI TestCase output invalid after retry: {error}")

    def _messages(self, task, task_spec, criteria) -> list[dict[str, str]]:
        criteria_payload = [
            {
                "id": item.id,
                "key": item.criterion_key,
                "name": item.name,
                "category": item.category,
                "severity": item.severity,
                "description": item.description,
                "trigger_condition": item.trigger_condition,
            }
            for item in criteria
        ]
        task_spec_payload = {
            "role": task_spec.role,
            "goal": task_spec.goal,
            "flow_nodes": task_spec.flow_nodes,
            "knowledge_points": task_spec.knowledge_points,
            "constraints": task_spec.constraints,
            "fatal_rules": task_spec.fatal_rules,
            "ending_conditions": task_spec.ending_conditions,
        }
        return [
            {
                "role": "system",
                "content": (
                    "你是 LLMTestCaseGenerator，只负责根据任务生成测试场景。"
                    "输出必须是严格 JSON，不要 Markdown，不要解释。"
                    "至少生成 8 个明显贴合当前业务的不同场景。"
                    "target_criteria_ids 只能使用输入中的 EvaluationCriterion id。"
                    "FAQ 和 fatal 规则必须分别至少被一个场景覆盖。"
                    "fallback_behavior_script 仅用于模型失败时的规则降级。"
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "task": {
                            "name": task.name,
                            "raw_instruction": task.raw_instruction,
                        },
                        "task_spec": task_spec_payload,
                        "criteria": criteria_payload,
                        "output_json_schema": TEST_CASE_OUTPUT_SCHEMA,
                    },
                    ensure_ascii=False,
                ),
            },
        ]

    def _validate_criteria_coverage(self, test_cases, criteria) -> None:
        allowed_ids = {item.id for item in criteria}
        faq_ids = {item.id for item in criteria if item.category == "faq"}
        fatal_ids = {
            item.id
            for item in criteria
            if item.severity == "fatal" or item.category == "risk"
        }
        covered_ids: set[str] = set()
        for index, test_case in enumerate(test_cases):
            target_ids = set(test_case["target_criteria_ids"])
            if not target_ids <= allowed_ids:
                raise AIOutputValidationError(
                    f"test_cases[{index}].target_criteria_ids contains unknown criterion"
                )
            covered_ids.update(target_ids)
        if faq_ids and not faq_ids.intersection(covered_ids):
            raise AIOutputValidationError("FAQ criteria must be covered by at least one TestCase")
        if fatal_ids and not fatal_ids.intersection(covered_ids):
            raise AIOutputValidationError("fatal criteria must be covered by at least one TestCase")


class LLMUserSimulator:
    def __init__(self, model_client, test_case):
        self.model_client = model_client
        self.test_case = test_case
        self._should_stop = False

    def reply(self, user_turn_index: int, *, history: list[dict[str, str]]) -> str:
        error: Exception | None = None
        for _ in range(2):
            try:
                raw_output = self.model_client.complete(
                    self._messages(user_turn_index, history),
                    temperature=0.7,
                    response_format={"type": "json_object"},
                    max_tokens=512,
                )
                payload = json.loads(raw_output)
                validate_json_schema(payload, USER_REPLY_OUTPUT_SCHEMA)
                reply = payload["reply"].strip()
                if self._leaks_untriggered_hidden_information(reply, history):
                    raise AIOutputValidationError("reply leaks hidden_information before natural trigger")
                self._should_stop = payload["should_stop"]
                return reply
            except ModelClientError as current_error:
                error = current_error
                if "模型响应内容为空" in str(current_error):
                    continue
                raise
            except (json.JSONDecodeError, AIOutputValidationError) as current_error:
                error = current_error
        if isinstance(error, ModelClientError) and "模型响应内容为空" in str(error):
            raise AIOutputValidationError(EMPTY_USER_SIMULATOR_FALLBACK_REASON)
        raise AIOutputValidationError(f"AI user reply invalid after retry: {error}")

    def should_stop(self, reply: str) -> bool:
        return self._should_stop or bool(
            self.test_case.stop_condition and self.test_case.stop_condition in reply
        )

    def _messages(self, user_turn_index: int, history: list[dict[str, str]]) -> list[dict[str, str]]:
        return [
            {
                "role": "system",
                "content": (
                    "你是 LLMUserSimulator，只负责扮演本次测试场景中的真实用户。"
                    "回复要自然、口语化、有变化，并严格遵守 behavior_strategy。"
                    "hidden_information 仅用于角色一致性；除非对话自然触发，否则不得主动泄露。"
                    "输出必须是严格 JSON，不要 Markdown，不要解释。"
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "scenario_name": self.test_case.scenario_name,
                        "test_goal": self.test_case.test_goal,
                        "behavior_strategy": self.test_case.behavior_strategy,
                        "user_profile": self.test_case.user_profile,
                        "hidden_information": self.test_case.hidden_information,
                        "stop_condition": self.test_case.stop_condition,
                        "user_turn_index": user_turn_index,
                        "conversation_history": history,
                        "output_json_schema": USER_REPLY_OUTPUT_SCHEMA,
                    },
                    ensure_ascii=False,
                ),
            },
        ]

    def _leaks_untriggered_hidden_information(
        self,
        reply: str,
        history: list[dict[str, str]],
    ) -> bool:
        history_text = "\n".join(item.get("content", "") for item in history)
        for value in self.test_case.hidden_information.values():
            if isinstance(value, str) and len(value) >= 2 and value in reply and value not in history_text:
                return True
        return False
