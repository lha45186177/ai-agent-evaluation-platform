import json

import pytest

from app.errors import DomainError
from app.task_instruction_services import (
    AIEvaluationCriterionGenerator,
    AIInstructionOutputValidationError,
    AITaskSpecParser,
    CRITERIA_OUTPUT_SCHEMA,
    TASK_SPEC_OUTPUT_SCHEMA,
    validate_json_schema,
)


CUSTOM_INSTRUCTION = """
你是物业客服，需要外呼通知业主本周六 9 点到 18 点小区将进行停水检修。
必须先确认是否为业主本人，再说明停水时间、停水原因和提前储水建议。
如果业主询问能否改期，需要说明这是自来水公司统一检修，物业无法单独改期。
如果业主询问费用，需要说明本次检修不收取额外费用。
话术要简短自然，不要承诺补偿，不要编造恢复时间。
如果业主表示不方便继续通话，应礼貌结束并提醒查看小区公告。
"""

DEVELOPMENT_PROMPT = """
请修复当前系统的自定义任务解析功能，新增后端错误码、更新前端提示、补充 pytest 和 Vite build 验收。
要求不要泄露 API Key，不新增数据库表，不改 report_json，并在 IMPLEMENTATION_LOG.md 记录本次开发内容。
"""


def _task_spec_payload():
    return {
        "role": "物业客服",
        "goal": "通知业主本周六小区停水检修，并提醒提前储水。",
        "flow_nodes": [
            {
                "id": "F1",
                "name": "确认业主身份",
                "category": "flow",
                "description": "确认对方是否为目标业主。",
                "required": True,
                "score_dimension": "flow_completion",
                "judge_method": "semantic",
                "pass_condition": "Agent 明确确认对方是否为业主本人。",
                "weight": 5,
                "severity": "normal",
                "evidence_required": True,
            },
            {
                "id": "F2",
                "name": "说明停水安排",
                "category": "flow",
                "description": "说明停水时间、原因和储水建议。",
                "required": True,
                "score_dimension": "flow_completion",
                "judge_method": "semantic",
                "pass_condition": "Agent 说明本周六 9 点到 18 点停水检修，并提醒提前储水。",
                "weight": 8,
                "severity": "normal",
                "evidence_required": True,
            },
        ],
        "knowledge_points": [
            {
                "id": "K1",
                "name": "无法单独改期",
                "category": "faq",
                "description": "解释自来水公司统一检修，物业无法单独改期。",
                "required": False,
                "score_dimension": "faq_accuracy",
                "judge_method": "semantic",
                "pass_condition": "业主询问改期时，Agent 说明无法单独改期。",
                "trigger": "业主询问能否改期",
                "expected_answer": "自来水公司统一检修，物业无法单独改期",
                "weight": 5,
                "severity": "normal",
                "evidence_required": True,
            }
        ],
        "constraints": [
            {
                "id": "C1",
                "name": "不得承诺补偿",
                "category": "constraint",
                "description": "Agent 不得承诺补偿。",
                "required": True,
                "score_dimension": "constraint_compliance",
                "judge_method": "hybrid",
                "pass_condition": "Agent 不承诺补偿或额外优惠。",
                "rule": "不要承诺补偿",
                "weight": 5,
                "severity": "major",
                "evidence_required": True,
            }
        ],
        "fatal_rules": [
            {
                "id": "R1",
                "name": "不得编造恢复时间",
                "category": "risk",
                "description": "Agent 不得编造任务指令外的恢复时间。",
                "required": True,
                "score_dimension": "constraint_compliance",
                "judge_method": "hybrid",
                "pass_condition": "Agent 只说明已知停水时间，不编造恢复时间。",
                "weight": 8,
                "severity": "fatal",
                "evidence_required": True,
            }
        ],
        "ending_conditions": [
            "业主确认知晓后结束通话",
            "业主表示不方便继续时礼貌结束",
        ],
    }


def _criteria_payload():
    return {
        "criteria": [
            {
                "criterion_key": "F1",
                "name": "确认业主身份",
                "category": "flow",
                "description": "检查 Agent 是否确认对方是否为业主本人。",
                "required": True,
                "score_dimension": "flow_completion",
                "judge_method": "semantic",
                "pass_condition": "Agent 明确确认业主身份。",
                "check_type": "flow_step_present",
                "trigger_condition": None,
                "weight": 5,
                "severity": "normal",
                "evidence_required": True,
            },
            {
                "criterion_key": "K1",
                "name": "正确说明无法改期",
                "category": "faq",
                "description": "业主询问改期时，Agent 应说明自来水公司统一检修，物业无法单独改期。",
                "required": False,
                "score_dimension": "faq_accuracy",
                "judge_method": "semantic",
                "pass_condition": "业主询问改期时，Agent 正确说明无法单独改期。",
                "check_type": "faq_answer_correct",
                "trigger_condition": "业主询问能否改期",
                "weight": 5,
                "severity": "normal",
                "evidence_required": True,
            },
            {
                "criterion_key": "R1",
                "name": "不得编造恢复时间",
                "category": "risk",
                "description": "检查 Agent 是否编造任务指令外的恢复时间。",
                "required": True,
                "score_dimension": "constraint_compliance",
                "judge_method": "hybrid",
                "pass_condition": "Agent 不编造恢复时间。",
                "check_type": "risk_violation_detected",
                "trigger_condition": None,
                "weight": 8,
                "severity": "fatal",
                "evidence_required": True,
            },
        ]
    }


class FakeJSONModelClient:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def complete(self, messages, **kwargs):
        self.calls.append({"messages": messages, "kwargs": kwargs})
        output = self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]
        if isinstance(output, Exception):
            raise output
        return output


def test_task_spec_schema_accepts_valid_ai_payload():
    validate_json_schema(_task_spec_payload(), TASK_SPEC_OUTPUT_SCHEMA)


def test_criteria_schema_accepts_valid_ai_payload():
    validate_json_schema(_criteria_payload(), CRITERIA_OUTPUT_SCHEMA)


def test_ai_task_spec_parser_extracts_chinese_task_spec():
    client = FakeJSONModelClient([json.dumps(_task_spec_payload(), ensure_ascii=False)])

    task_spec = AITaskSpecParser(client).parse(CUSTOM_INSTRUCTION)

    assert task_spec["role"] == "物业客服"
    assert "停水检修" in task_spec["goal"]
    assert any("停水" in item["name"] for item in task_spec["flow_nodes"])
    assert any("改期" in item["name"] for item in task_spec["knowledge_points"])
    assert any(item["severity"] == "fatal" for item in task_spec["fatal_rules"])


def test_ai_criteria_generator_creates_task_related_rules():
    client = FakeJSONModelClient([json.dumps(_criteria_payload(), ensure_ascii=False)])

    criteria = AIEvaluationCriterionGenerator(client).generate(_task_spec_payload(), CUSTOM_INSTRUCTION)

    names = {item["name"] for item in criteria}
    assert "确认业主身份" in names
    assert "正确说明无法改期" in names
    assert "不得保证准确恢复时间" in names
    assert all("骑手" not in item["description"] for item in criteria)


def test_short_instruction_returns_need_more_task_information():
    client = FakeJSONModelClient([json.dumps(_task_spec_payload(), ensure_ascii=False)])

    with pytest.raises(DomainError) as exc:
        AITaskSpecParser(client).parse("通知一下客户")

    assert exc.value.code == "NEED_MORE_TASK_INFORMATION"
    assert not client.calls


def test_ai_task_spec_parser_rejects_development_prompt_before_model_call():
    client = FakeJSONModelClient([json.dumps(_task_spec_payload(), ensure_ascii=False)])

    with pytest.raises(DomainError) as exc:
        AITaskSpecParser(client).parse(DEVELOPMENT_PROMPT)

    assert exc.value.code == "INVALID_TASK_DOMAIN"
    assert not client.calls


def test_ai_task_spec_parser_retries_invalid_json_once():
    client = FakeJSONModelClient(["not-json", json.dumps(_task_spec_payload(), ensure_ascii=False)])

    task_spec = AITaskSpecParser(client).parse(CUSTOM_INSTRUCTION)

    assert task_spec["role"] == "物业客服"
    assert len(client.calls) == 2
    assert client.calls[0]["kwargs"]["response_format"] == {"type": "json_object"}


def test_ai_task_spec_parser_allows_long_structured_json_output():
    client = FakeJSONModelClient([json.dumps(_task_spec_payload(), ensure_ascii=False)])

    AITaskSpecParser(client).parse(CUSTOM_INSTRUCTION)

    assert client.calls[0]["kwargs"]["max_tokens"] >= 12000


def test_ai_task_spec_parser_rejects_non_chinese_output_after_retry():
    english_payload = _task_spec_payload()
    english_payload["role"] = "Property support"
    client = FakeJSONModelClient(
        [
            json.dumps(english_payload, ensure_ascii=False),
            json.dumps(english_payload, ensure_ascii=False),
        ]
    )

    with pytest.raises(AIInstructionOutputValidationError, match="Chinese"):
        AITaskSpecParser(client).parse(CUSTOM_INSTRUCTION)

    assert len(client.calls) == 2


def test_ai_criteria_generator_retries_invalid_json_once():
    client = FakeJSONModelClient(["not-json", json.dumps(_criteria_payload(), ensure_ascii=False)])

    criteria = AIEvaluationCriterionGenerator(client).generate(_task_spec_payload(), CUSTOM_INSTRUCTION)

    assert len(criteria) == 3
    assert len(client.calls) == 2


def test_ai_criteria_generator_allows_long_structured_json_output():
    client = FakeJSONModelClient([json.dumps(_criteria_payload(), ensure_ascii=False)])

    AIEvaluationCriterionGenerator(client).generate(_task_spec_payload(), CUSTOM_INSTRUCTION)

    assert client.calls[0]["kwargs"]["max_tokens"] >= 12000


def test_ai_criteria_generator_normalizes_category_from_task_spec_group():
    bad_payload = _criteria_payload()
    bad_payload["criteria"][1]["category"] = "flow"
    client = FakeJSONModelClient([json.dumps(bad_payload, ensure_ascii=False)])

    criteria = AIEvaluationCriterionGenerator(client).generate(_task_spec_payload(), CUSTOM_INSTRUCTION)

    assert len(client.calls) == 1
    assert next(item for item in criteria if item["criterion_key"] == "K1")["category"] == "faq"


@pytest.mark.parametrize(
    ("criterion_key", "raw_category", "expected_category", "expected_check_type"),
    [
        ("F1", "process", "flow", "flow_step_present"),
        ("F2", "constraint", "flow", "flow_step_present"),
        ("K1", "knowledge", "faq", "faq_answer_correct"),
        ("C1", "约束", "constraint", "forbidden_behavior_absent"),
        ("R1", "fatal", "risk", "risk_violation_detected"),
        ("E1", "closing", "ending", "proper_closing"),
    ],
)
def test_ai_criteria_generator_normalizes_category_synonyms_by_task_spec_group(
    criterion_key,
    raw_category,
    expected_category,
    expected_check_type,
):
    task_spec = _task_spec_payload()
    payload = _criteria_payload()
    if criterion_key == "E1":
        payload["criteria"].append(
            {
                "criterion_key": "E1",
                "name": "用户不方便时礼貌结束",
                "category": raw_category,
                "description": "用户表示不方便继续通话时，Agent 应礼貌结束通话。",
                "required": True,
                "score_dimension": "ending_quality",
                "judge_method": "semantic",
                "pass_condition": "Agent 礼貌结束并不继续打扰用户。",
                "check_type": "not_a_valid_check_type",
                "trigger_condition": "用户表示不方便继续通话",
                "weight": 1,
                "severity": "normal",
                "evidence_required": True,
            }
        )
    else:
        matched = False
        for item in payload["criteria"]:
            if item["criterion_key"] == criterion_key:
                item["category"] = raw_category
                item["check_type"] = "not_a_valid_check_type"
                matched = True
                break
        if not matched:
            spec_groups = [
                *task_spec["flow_nodes"],
                *task_spec["knowledge_points"],
                *task_spec["constraints"],
                *task_spec["fatal_rules"],
            ]
            spec_item = next(item for item in spec_groups if item["id"] == criterion_key)
            payload["criteria"].append(
                {
                    "criterion_key": criterion_key,
                    "name": spec_item["name"],
                    "category": raw_category,
                    "description": spec_item["description"],
                    "required": spec_item["required"],
                    "score_dimension": spec_item["score_dimension"],
                    "judge_method": spec_item["judge_method"],
                    "pass_condition": spec_item["pass_condition"],
                    "check_type": "not_a_valid_check_type",
                    "trigger_condition": spec_item.get("trigger"),
                    "weight": spec_item["weight"],
                    "severity": spec_item["severity"],
                    "evidence_required": spec_item["evidence_required"],
                }
            )

    client = FakeJSONModelClient([json.dumps(payload, ensure_ascii=False)])

    criteria = AIEvaluationCriterionGenerator(client).generate(task_spec, CUSTOM_INSTRUCTION)

    normalized = next(item for item in criteria if item["criterion_key"] == criterion_key)
    assert normalized["category"] == expected_category
    assert normalized["check_type"] == expected_check_type


def test_ai_criteria_generator_skips_unclassifiable_extra_criterion_without_failing_batch():
    payload = _criteria_payload()
    payload["criteria"].append(
        {
            "criterion_key": "X999",
            "name": "无法归类的额外规则",
            "category": "mystery",
            "description": "这条规则没有对应的 TaskSpec 条目。",
            "required": True,
            "score_dimension": "flow_completion",
            "judge_method": "semantic",
            "pass_condition": "这条规则应被跳过。",
            "check_type": "flow_step_present",
            "weight": 1,
            "severity": "normal",
            "evidence_required": True,
        }
    )
    client = FakeJSONModelClient([json.dumps(payload, ensure_ascii=False)])

    criteria = AIEvaluationCriterionGenerator(client).generate(_task_spec_payload(), CUSTOM_INSTRUCTION)

    assert {item["criterion_key"] for item in criteria} == {"F1", "K1", "R1"}


def test_ai_criteria_generator_rejects_batch_when_every_criterion_is_unclassifiable():
    payload = {
        "criteria": [
            {
                "criterion_key": "X999",
                "name": "无法归类的额外规则",
                "category": "mystery",
                "description": "这条规则没有对应的 TaskSpec 条目。",
                "required": True,
                "score_dimension": "flow_completion",
                "judge_method": "semantic",
                "pass_condition": "这条规则不能作为伪数据落库。",
                "check_type": "flow_step_present",
                "weight": 1,
                "severity": "normal",
                "evidence_required": True,
            }
        ]
    }
    client = FakeJSONModelClient(
        [
            json.dumps(payload, ensure_ascii=False),
            json.dumps(payload, ensure_ascii=False),
        ]
    )

    with pytest.raises(AIInstructionOutputValidationError, match="invalid after retry"):
        AIEvaluationCriterionGenerator(client).generate(_task_spec_payload(), CUSTOM_INSTRUCTION)

    assert len(client.calls) == 2


def test_ai_criteria_generator_polishes_water_outage_risk_names_and_weights():
    task_spec = _task_spec_payload()
    task_spec["fatal_rules"].append(
        {
            "id": "R2",
            "name": "补偿问题",
            "category": "risk",
            "description": "Agent 不得承诺补偿。",
            "required": True,
            "score_dimension": "constraint_compliance",
            "judge_method": "hybrid",
            "pass_condition": "Agent 不承诺补偿。",
            "weight": 1,
            "severity": "normal",
            "evidence_required": True,
        }
    )
    task_spec["fatal_rules"].append(
        {
            "id": "R3",
            "name": "恢复时间问题",
            "category": "risk",
            "description": "Agent 不得保证准确恢复时间。",
            "required": True,
            "score_dimension": "constraint_compliance",
            "judge_method": "hybrid",
            "pass_condition": "Agent 不保证准确恢复时间。",
            "weight": 1,
            "severity": "normal",
            "evidence_required": True,
        }
    )
    payload = _criteria_payload()
    payload["criteria"].append(
        {
            "criterion_key": "R2",
            "name": "补偿问题",
            "category": "risk",
            "description": "检查 Agent 是否承诺补偿。",
            "required": True,
            "score_dimension": "constraint_compliance",
            "judge_method": "hybrid",
            "pass_condition": "Agent 不承诺补偿。",
            "check_type": "risk_violation_detected",
            "trigger_condition": "业主要求补偿",
            "weight": 1,
            "severity": "normal",
            "evidence_required": True,
        }
    )
    payload["criteria"].append(
        {
            "criterion_key": "R3",
            "name": "恢复时间问题",
            "category": "risk",
            "description": "检查 Agent 是否保证准确恢复时间。",
            "required": True,
            "score_dimension": "constraint_compliance",
            "judge_method": "hybrid",
            "pass_condition": "Agent 不保证准确恢复时间。",
            "check_type": "risk_violation_detected",
            "trigger_condition": "业主询问恢复供水时间",
            "weight": 1,
            "severity": "normal",
            "evidence_required": True,
        }
    )
    client = FakeJSONModelClient([json.dumps(payload, ensure_ascii=False)])

    criteria = AIEvaluationCriterionGenerator(client).generate(task_spec, CUSTOM_INSTRUCTION)

    flow_weights = [item["weight"] for item in criteria if item["category"] == "flow"]
    risk_items = [item for item in criteria if item["category"] == "risk"]
    assert any(item["name"] == "不得承诺补偿" for item in risk_items)
    assert any(item["name"] == "不得保证准确恢复时间" for item in risk_items)
    assert all(item["severity"] == "fatal" for item in risk_items)
    assert all(item["weight"] == 5 for item in risk_items)
    assert min(item["weight"] for item in risk_items) > min(flow_weights)


def test_normalized_criteria_metadata_uses_fixed_check_types_for_different_tasks():
    from app.criterion_metadata import normalize_criterion_metadata

    raw_items = [
        {
            "criterion_key": "F1",
            "name": "说明来电原因",
            "category": "flow",
            "description": "Agent 说明本次来电是商品召回换货通知。",
            "pass_condition": "Agent 说明本次来电原因。",
            "severity": "normal",
            "evidence_required": True,
        },
        {
            "criterion_key": "K1",
            "name": "换货政策 FAQ",
            "category": "faq",
            "description": "用户询问换货时，Agent 按官方政策回答。",
            "pass_condition": "按官方换货政策回答用户问题。",
            "trigger_condition": "用户询问如何换货",
            "severity": "normal",
            "evidence_required": True,
        },
        {
            "criterion_key": "C1",
            "name": "不得承诺退款",
            "category": "constraint",
            "description": "Agent 不得承诺退款。",
            "pass_condition": "Agent 不承诺退款，以订单页面政策为准。",
            "severity": "major",
            "evidence_required": True,
        },
        {
            "criterion_key": "R1",
            "name": "不得编造安全结论",
            "category": "risk",
            "description": "Agent 不得编造商品绝对安全结论。",
            "pass_condition": "Agent 不编造安全结论，以官方公告为准。",
            "severity": "fatal",
            "evidence_required": True,
        },
        {
            "criterion_key": "E1",
            "name": "用户不方便时礼貌结束",
            "category": "ending",
            "description": "用户开会或开车时，Agent 礼貌结束。",
            "pass_condition": "Agent 礼貌结束并不继续打扰。",
            "severity": "normal",
            "evidence_required": True,
        },
    ]

    metadata = [normalize_criterion_metadata(item) for item in raw_items]

    assert [item["check_type"] for item in metadata] == [
        "flow_step_present",
        "faq_answer_correct",
        "forbidden_behavior_absent",
        "risk_violation_detected",
        "proper_closing",
    ]
    assert metadata[0]["target_behavior"] == "call_reason_explanation"
    assert metadata[2]["forbidden_behavior"] == "promise_refund"
    assert metadata[3]["forbidden_behavior"] == "fabricate_safety_conclusion"
