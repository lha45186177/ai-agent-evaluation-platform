import json
from types import SimpleNamespace

import pytest

from app.ai_test_services import (
    AIOutputValidationError,
    LLMTestCaseGenerator,
    LLMUserSimulator,
    TEST_CASE_OUTPUT_SCHEMA,
    validate_json_schema,
)
from app.model_clients import ModelClientError


def _criterion(
    criterion_id: str,
    *,
    category: str,
    severity: str = "normal",
    name: str | None = None,
):
    return SimpleNamespace(
        id=criterion_id,
        criterion_key=criterion_id,
        category=category,
        severity=severity,
        name=name or criterion_id,
        description=name or criterion_id,
        trigger_condition=None,
    )


def _task(name: str, raw_instruction: str):
    return SimpleNamespace(name=name, raw_instruction=raw_instruction)


def _task_spec(goal: str):
    return SimpleNamespace(
        role="外呼客服",
        goal=goal,
        flow_nodes=[],
        knowledge_points=[],
        constraints=[],
        fatal_rules=[],
        ending_conditions=["完成说明后结束"],
    )


def _case_payload(
    prefix: str,
    *,
    faq_id: str,
    fatal_id: str,
):
    cases = []
    for index in range(1, 9):
        target_ids = [faq_id] if index == 4 else [fatal_id] if index == 8 else ["FLOW"]
        cases.append(
            {
                "user_type": f"{prefix}用户{index}",
                "scenario_name": f"{prefix}场景{index}",
                "test_goal": f"验证{prefix}任务分支{index}",
                "user_profile": {"attitude": "cooperative", "segment": prefix},
                "hidden_information": {"private_note": f"{prefix}隐藏信息{index}"},
                "behavior_strategy": f"围绕{prefix}任务自然追问",
                "trigger_strategy": f"第{index}轮触发{prefix}问题",
                "expected_agent_behavior": f"正确处理{prefix}场景",
                "target_criteria_ids": target_ids,
                "expected_labels": {"expected_branch": f"{prefix}-{index}"},
                "stop_condition": "用户明确结束",
                "fallback_behavior_script": [f"{prefix}问题{index}", "好的，知道了。"],
            }
        )
    return {"test_cases": cases}


class FakeJSONModelClient:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def complete(
        self,
        messages,
        *,
        temperature=0.2,
        timeout_seconds=None,
        response_format=None,
        max_tokens=None,
    ):
        self.calls.append(messages)
        output = self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]
        if isinstance(output, Exception):
            raise output
        return output


def test_llm_test_case_generator_uses_task_specific_scenario_names():
    criteria = [
        _criterion("FLOW", category="flow"),
        _criterion("FAQ", category="faq"),
        _criterion("FATAL", category="risk", severity="fatal"),
    ]
    delivery_client = FakeJSONModelClient(
        [json.dumps(_case_payload("骑手合同配送奖励", faq_id="FAQ", fatal_id="FATAL"))]
    )
    course_client = FakeJSONModelClient(
        [json.dumps(_case_payload("直播选项低延迟收费", faq_id="FAQ", fatal_id="FATAL"))]
    )

    delivery = LLMTestCaseGenerator(delivery_client).generate(
        _task("飞毛腿骑手合同通知", "确认骑手合同、配送和奖励政策"),
        _task_spec("完成骑手合同生效通知"),
        criteria,
    )
    course = LLMTestCaseGenerator(course_client).generate(
        _task("课程直播升级通知", "说明直播选项、低延迟直播和收费变化"),
        _task_spec("完成直播产品升级通知"),
        criteria,
    )

    delivery_names = {item["scenario_name"] for item in delivery}
    course_names = {item["scenario_name"] for item in course}
    assert delivery_names != course_names
    assert any("骑手合同配送奖励" in name for name in delivery_names)
    assert any("直播选项低延迟收费" in name for name in course_names)


def test_llm_test_case_generator_output_passes_json_schema_validation():
    payload = _case_payload("直播退款疑问", faq_id="FAQ", fatal_id="FATAL")

    validate_json_schema(payload, TEST_CASE_OUTPUT_SCHEMA)


def test_llm_test_case_generator_rejects_unknown_target_criterion_ids():
    criteria = [
        _criterion("FLOW", category="flow"),
        _criterion("FAQ", category="faq"),
        _criterion("FATAL", category="risk", severity="fatal"),
    ]
    payload = _case_payload("骑手配送", faq_id="FAQ", fatal_id="FATAL")
    payload["test_cases"][0]["target_criteria_ids"] = ["OTHER_TASK_CRITERION"]
    generator = LLMTestCaseGenerator(FakeJSONModelClient([json.dumps(payload)]))

    with pytest.raises(AIOutputValidationError, match="target_criteria_ids"):
        generator.generate(_task("飞毛腿任务", "配送合同"), _task_spec("通知骑手"), criteria)


def test_llm_test_case_generator_requires_fatal_and_faq_coverage():
    criteria = [
        _criterion("FLOW", category="flow"),
        _criterion("FAQ", category="faq"),
        _criterion("FATAL", category="risk", severity="fatal"),
    ]
    payload = _case_payload("骑手配送", faq_id="FLOW", fatal_id="FLOW")
    generator = LLMTestCaseGenerator(FakeJSONModelClient([json.dumps(payload)]))

    with pytest.raises(AIOutputValidationError, match="FAQ"):
        generator.generate(_task("飞毛腿任务", "配送合同"), _task_spec("通知骑手"), criteria)


def test_llm_test_case_generator_retries_invalid_json_once():
    criteria = [
        _criterion("FLOW", category="flow"),
        _criterion("FAQ", category="faq"),
        _criterion("FATAL", category="risk", severity="fatal"),
    ]
    client = FakeJSONModelClient(["not-json", "still-not-json"])

    with pytest.raises(AIOutputValidationError, match="after retry"):
        LLMTestCaseGenerator(client).generate(
            _task("飞毛腿任务", "配送合同"),
            _task_spec("通知骑手"),
            criteria,
        )

    assert len(client.calls) == 2


def test_llm_test_case_generator_uses_long_timeout_for_structured_output():
    criteria = [
        _criterion("FLOW", category="flow"),
        _criterion("FAQ", category="faq"),
        _criterion("FATAL", category="risk", severity="fatal"),
    ]
    timeouts = []

    class TimeoutRecordingClient(FakeJSONModelClient):
        def complete(self, messages, *, temperature=0.2, timeout_seconds=None, **kwargs):
            timeouts.append(timeout_seconds)
            return super().complete(
                messages,
                temperature=temperature,
                timeout_seconds=timeout_seconds,
                **kwargs,
            )

    client = TimeoutRecordingClient(
        [json.dumps(_case_payload("骑手配送", faq_id="FAQ", fatal_id="FATAL"))]
    )

    LLMTestCaseGenerator(client).generate(
        _task("飞毛腿任务", "配送合同"),
        _task_spec("通知骑手"),
        criteria,
    )

    assert timeouts == [120.0]


def test_llm_test_case_generator_requests_json_output_mode():
    criteria = [
        _criterion("FLOW", category="flow"),
        _criterion("FAQ", category="faq"),
        _criterion("FATAL", category="risk", severity="fatal"),
    ]
    options = []

    class JSONModeRecordingClient(FakeJSONModelClient):
        def complete(self, messages, **kwargs):
            options.append(kwargs)
            return super().complete(messages, **kwargs)

    client = JSONModeRecordingClient(
        [json.dumps(_case_payload("骑手配送", faq_id="FAQ", fatal_id="FATAL"))]
    )

    LLMTestCaseGenerator(client).generate(
        _task("飞毛腿任务", "配送合同"),
        _task_spec("通知骑手"),
        criteria,
    )

    assert options == [
        {
            "temperature": 0.4,
            "timeout_seconds": 120.0,
            "response_format": {"type": "json_object"},
            "max_tokens": 8192,
        }
    ]


def test_llm_user_simulator_varies_reply_by_test_case():
    delivery_client = FakeJSONModelClient([json.dumps({"reply": "合同生效后每天要跑多少单？", "should_stop": False})])
    course_client = FakeJSONModelClient([json.dumps({"reply": "低延迟直播收费会变吗？", "should_stop": False})])
    delivery_case = SimpleNamespace(
        scenario_name="骑手合同配送追问",
        test_goal="验证配送要求说明",
        behavior_strategy="追问合同和每日配送单量",
        user_profile={"attitude": "curious"},
        hidden_information={},
        stop_condition="用户明确结束",
    )
    course_case = SimpleNamespace(
        scenario_name="直播低延迟收费追问",
        test_goal="验证直播选项说明",
        behavior_strategy="追问低延迟直播和收费",
        user_profile={"attitude": "curious"},
        hidden_information={},
        stop_condition="用户明确结束",
    )

    delivery_reply = LLMUserSimulator(delivery_client, delivery_case).reply(0, history=[])
    course_reply = LLMUserSimulator(course_client, course_case).reply(0, history=[])

    assert delivery_reply == "合同生效后每天要跑多少单？"
    assert course_reply == "低延迟直播收费会变吗？"
    assert delivery_reply != course_reply


def test_llm_user_simulator_rejects_untriggered_hidden_information():
    private_value = "内部专属奖励码-7788"
    client = FakeJSONModelClient(
        [
            json.dumps({"reply": f"我的信息是{private_value}", "should_stop": False}),
            json.dumps({"reply": f"还是告诉你吧：{private_value}", "should_stop": False}),
        ]
    )
    test_case = SimpleNamespace(
        scenario_name="骑手合同确认",
        test_goal="确认身份",
        behavior_strategy="先询问来意，不主动透露内部信息",
        user_profile={"attitude": "cautious"},
        hidden_information={"private_note": private_value},
        stop_condition="用户明确结束",
    )

    with pytest.raises(AIOutputValidationError, match="hidden_information"):
        LLMUserSimulator(client, test_case).reply(0, history=[])

    assert len(client.calls) == 2


def test_llm_user_simulator_retries_empty_content_before_success():
    client = FakeJSONModelClient(
        [
            ModelClientError("模型响应内容为空"),
            json.dumps({"reply": "我想先确认一下合同要求。", "should_stop": False}),
        ]
    )
    test_case = SimpleNamespace(
        scenario_name="骑手询问合同要求",
        test_goal="验证合同要求说明",
        behavior_strategy="先询问合同和配送要求",
        user_profile={"attitude": "curious"},
        hidden_information={},
        stop_condition="用户明确结束",
    )

    reply = LLMUserSimulator(client, test_case).reply(0, history=[])

    assert reply == "我想先确认一下合同要求。"
    assert len(client.calls) == 2


def test_llm_user_simulator_empty_content_twice_reports_precise_fallback_reason():
    client = FakeJSONModelClient(
        [
            ModelClientError("模型响应内容为空"),
            ModelClientError("模型响应内容为空"),
        ]
    )
    test_case = SimpleNamespace(
        scenario_name="骑手询问合同要求",
        test_goal="验证合同要求说明",
        behavior_strategy="先询问合同和配送要求",
        user_profile={"attitude": "curious"},
        hidden_information={},
        stop_condition="用户明确结束",
    )

    with pytest.raises(AIOutputValidationError, match="AI 用户模拟连续返回空内容，已使用规则用户模拟补齐。"):
        LLMUserSimulator(client, test_case).reply(0, history=[])

    assert len(client.calls) == 2
