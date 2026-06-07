import json

from test_ai_test_api import _ai_case_payloads, _configure_model


CUSTOM_INSTRUCTION = """
你是物业客服，需要外呼通知业主本周六 9 点到 18 点小区将进行停水检修。
必须先确认是否为业主本人，再说明停水时间、停水原因和提前储水建议。
如果业主询问能否改期，需要说明这是自来水公司统一检修，物业无法单独改期。
如果业主询问费用，需要说明本次检修不收取额外费用。
话术要简短自然，不要承诺补偿，不要编造恢复时间。
如果业主表示不方便继续通话，应礼貌结束并提醒查看小区公告。
"""

DEVELOPMENT_PROMPT = """
请根据以下 PRD 实现 MVP Custom Task Instruction Parser，新增后端服务、错误码、测试用例和前端提示。
验收要求包括 python -m pytest -v、npm.cmd run build、git diff --check，不要泄露 API Key，不改 report_json。
"""


def _custom_spec_payload():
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


def _custom_criteria_payload():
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
                "trigger_condition": None,
                "weight": 5,
                "severity": "normal",
                "evidence_required": True,
            },
            {
                "criterion_key": "F2",
                "name": "说明停水安排",
                "category": "flow",
                "description": "检查 Agent 是否说明停水时间、原因和储水建议。",
                "required": True,
                "score_dimension": "flow_completion",
                "judge_method": "semantic",
                "pass_condition": "Agent 说明本周六 9 点到 18 点停水检修，并提醒提前储水。",
                "trigger_condition": None,
                "weight": 8,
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
                "trigger_condition": None,
                "weight": 8,
                "severity": "fatal",
                "evidence_required": True,
            },
        ]
    }


class FakeInstructionModelClient:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def complete(self, messages, **kwargs):
        self.calls.append({"messages": messages, "kwargs": kwargs})
        output = self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]
        if isinstance(output, Exception):
            raise output
        return output


def _create_pasted_text_task(client, raw_instruction=CUSTOM_INSTRUCTION):
    response = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "物业停水通知评测",
            "source_type": "pasted_text",
            "raw_instruction": raw_instruction,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_pasted_text_task_generates_task_spec_and_criteria(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(_custom_spec_payload(), ensure_ascii=False),
            json.dumps(_custom_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    task = _create_pasted_text_task(client)

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    assert response.status_code == 201
    body = response.json()
    assert body["task"]["status"] == "criteria_generated"
    assert body["task_spec"]["role"] == "物业客服"
    assert "停水检修" in body["task_spec"]["goal"]
    assert {item["category"] for item in body["criteria"]} >= {"flow", "faq", "risk"}
    assert any("停水" in item["name"] for item in body["criteria"])
    assert all("骑手" not in item["description"] for item in body["criteria"])

    saved_spec = client.get(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")
    saved_criteria = client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria")
    assert saved_spec.status_code == 200
    assert saved_criteria.status_code == 200
    assert saved_spec.json()["role"] == "物业客服"
    assert len(saved_criteria.json()) == len(body["criteria"])


def test_short_pasted_text_task_returns_need_more_information(client, monkeypatch):
    _configure_model(monkeypatch)
    task = _create_pasted_text_task(client, raw_instruction="通知客户")

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "NEED_MORE_TASK_INFORMATION"
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria").json() == []


def test_invalid_task_domain_does_not_persist_task_spec_or_criteria(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(_custom_spec_payload(), ensure_ascii=False),
            json.dumps(_custom_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    task = _create_pasted_text_task(client, raw_instruction=DEVELOPMENT_PROMPT)

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_TASK_DOMAIN"
    assert fake_client.calls == []
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/task-spec").status_code == 404
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria").json() == []


def test_invalid_ai_output_after_retry_does_not_persist_fake_task_spec_or_criteria(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(["not-json", "still-not-json"])

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    task = _create_pasted_text_task(client)

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "TASK_INSTRUCTION_PARSE_FAILED"
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/task-spec").status_code == 404
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria").json() == []


def test_builtin_task_generation_still_uses_deterministic_template(client):
    response = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "飞毛腿内置任务回归",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    )
    assert response.status_code == 201
    task = response.json()

    generated = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    assert generated.status_code == 201
    body = generated.json()
    assert body["task_spec"]["role"] == "美团外卖骑手站长"
    assert body["task_spec"]["goal"] == "通知骑手飞毛腿合同已生效，并确认是否可以开始配送"
    assert any(item["criterion_key"] == "R1" for item in body["criteria"])


def test_custom_task_can_continue_to_generate_ai_test_cases(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(_custom_spec_payload(), ensure_ascii=False),
            json.dumps(_custom_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    task = _create_pasted_text_task(client)
    generated = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")
    assert generated.status_code == 201
    confirmed = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec/confirm")
    assert confirmed.status_code == 200

    criteria = client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria").json()
    flow_id = next(item["id"] for item in criteria if item["category"] == "flow")
    faq_id = next(item["id"] for item in criteria if item["category"] == "faq")
    fatal_id = next(item["id"] for item in criteria if item["severity"] == "fatal")
    payloads = _ai_case_payloads(client, task["id"])
    for index, payload in enumerate(payloads, start=1):
        payload["scenario_name"] = f"物业停水检修场景{index}"
        payload["test_goal"] = f"验证物业停水通知分支{index}"
        payload["target_criteria_ids"] = [faq_id] if index == 4 else [fatal_id] if index == 8 else [flow_id]

    class FakeLLMTestCaseGenerator:
        def generate(self, task, task_spec, criteria):
            return payloads

    import app.conversation_services as conversation_services

    monkeypatch.setattr(conversation_services, "LLMTestCaseGenerator", FakeLLMTestCaseGenerator)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "llm_generated"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["generated_count"] == 8
    assert body["effective_test_case_source"] == "llm_generated"
    assert all("物业停水检修" in item["scenario_name"] for item in body["test_cases"])

    conversations = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "mock",
            "user_simulator_source": "rule_based",
        },
    )
    assert conversations.status_code == 201
    assert conversations.json()["completed_count"] == 8

    evaluation = client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    assert evaluation.status_code == 201
    assert evaluation.json()["evaluated_count"] == 8

    report = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report")
    assert report.status_code == 201
    assert report.json()["status"] == "generated"
    assert "物业停水通知评测" in report.json()["markdown_content"]
