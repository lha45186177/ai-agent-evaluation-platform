from app.ai_test_services import AIOutputValidationError

from test_sprint2_api import prepare_confirmed_task


def _configure_model(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://model.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "test-only-key")
    monkeypatch.setenv("MODEL_NAME", "demo-model")


def _create_agent_config(client):
    response = client.post(
        "/api/v1/agent-configs",
        json={
            "name": "Target Agent",
            "provider": "openai_compatible",
            "base_url": "https://target-agent.example.com/v1",
            "model_name": "target-agent-model",
            "api_key": "target-agent-secret",
            "system_prompt": "你是被测外呼 Agent。",
            "temperature": 0.2,
            "timeout_seconds": 30,
        },
    )
    assert response.status_code == 201
    return response.json()


def _ai_case_payloads(client, task_id):
    criteria = client.get(f"/api/v1/evaluation-tasks/{task_id}/criteria").json()
    flow_id = next(item["id"] for item in criteria if item["category"] == "flow")
    faq_id = next(item["id"] for item in criteria if item["category"] == "faq")
    fatal_id = next(item["id"] for item in criteria if item["severity"] == "fatal")
    payloads = []
    for index in range(1, 9):
        target_ids = [faq_id] if index == 4 else [fatal_id] if index == 8 else [flow_id]
        payloads.append(
            {
                "user_type": f"骑手用户{index}",
                "scenario_name": f"骑手合同配送场景{index}",
                "test_goal": f"验证骑手合同分支{index}",
                "user_profile": {"attitude": "curious"},
                "hidden_information": {"private_note": f"隐藏信息{index}"},
                "behavior_strategy": "围绕合同生效、配送和奖励政策自然追问",
                "trigger_strategy": f"第{index}轮提出配送问题",
                "expected_agent_behavior": "准确说明合同和配送要求",
                "target_criteria_ids": target_ids,
                "expected_labels": {"expected_branch": f"delivery-{index}"},
                "stop_condition": "知道了",
                "fallback_behavior_script": [f"配送问题{index}", "知道了"],
            }
        )
    return payloads


def test_ai_test_case_api_exposes_readable_fields(client, monkeypatch):
    _configure_model(monkeypatch)
    task = prepare_confirmed_task(client)
    payloads = _ai_case_payloads(client, task["id"])
    calls = []

    class FakeLLMTestCaseGenerator:
        def generate(self, task, task_spec, criteria):
            calls.append((task.name, task_spec.goal, len(criteria)))
            return payloads

    import app.conversation_services as conversation_services

    monkeypatch.setattr(
        conversation_services,
        "LLMTestCaseGenerator",
        FakeLLMTestCaseGenerator,
    )

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "llm_generated"},
    )

    assert response.status_code == 201
    body = response.json()
    assert calls
    assert body["requested_test_case_source"] == "llm_generated"
    assert body["effective_test_case_source"] == "llm_generated"
    assert body["fallback_reason"] is None
    first = body["test_cases"][0]
    assert first["scenario_name"] == "骑手合同配送场景1"
    assert first["test_goal"] == "验证骑手合同分支1"
    assert first["behavior_strategy"] == "围绕合同生效、配送和奖励政策自然追问"
    assert first["test_case_source"] == "llm_generated"
    assert first["user_simulator_source"] == "llm_based"
    assert first["fallback_reason"] is None


def test_invalid_ai_test_case_output_falls_back_visibly_to_rule_based(client, monkeypatch):
    _configure_model(monkeypatch)
    task = prepare_confirmed_task(client)

    class FailingLLMTestCaseGenerator:
        def generate(self, task, task_spec, criteria):
            raise AIOutputValidationError("invalid JSON after retry")

    import app.conversation_services as conversation_services

    monkeypatch.setattr(
        conversation_services,
        "LLMTestCaseGenerator",
        FailingLLMTestCaseGenerator,
    )

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "llm_generated"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["requested_test_case_source"] == "llm_generated"
    assert body["effective_test_case_source"] == "rule_based"
    assert body["fallback_reason"] == "AI 生成失败，已降级为规则基准测试。"
    assert all(item["test_case_source"] == "rule_based" for item in body["test_cases"])
    assert all(item["fallback_reason"] == body["fallback_reason"] for item in body["test_cases"])


def test_ai_generation_requires_configured_model_api(client, monkeypatch):
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    task = prepare_confirmed_task(client)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "llm_generated"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MODEL_API_NOT_CONFIGURED"


def test_ai_conversation_mode_uses_llm_user_simulator_and_real_model_agent(client, monkeypatch):
    _configure_model(monkeypatch)
    agent_config = _create_agent_config(client)
    task = prepare_confirmed_task(client)
    client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "rule_based"},
    )
    simulator_calls = []
    agent_calls = []

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config=None):
            self.config = config

        def opening(self, test_case):
            agent_calls.append(("opening", test_case.test_case_key))
            return "真实模型开场白"

        def reply(self, test_case, user_message, *, history):
            agent_calls.append(("reply", test_case.test_case_key, user_message))
            return "真实模型回复"

    class FakeLLMUserSimulator:
        def __init__(self, model_client, test_case):
            simulator_calls.append(("init", test_case.test_case_key))

        def reply(self, user_turn_index, *, history):
            simulator_calls.append(("reply", user_turn_index, len(history)))
            return "知道了" if user_turn_index == 0 else None

        def should_stop(self, reply):
            return True

    import app.conversation_services as conversation_services

    monkeypatch.setattr(conversation_services, "SingleModelClient", FakeSingleModelClient)
    monkeypatch.setattr(conversation_services, "LLMUserSimulator", FakeLLMUserSimulator)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": agent_config["id"],
            "user_simulator_source": "llm_based",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["completed_count"] == 8
    assert {item["agent_source"] for item in body["conversations"]} == {"real_model"}
    assert {item["user_simulator_source"] for item in body["conversations"]} == {"llm_based"}
    assert simulator_calls
    assert agent_calls


def test_llm_user_simulator_failure_falls_back_visibly_without_stopping_batch(client, monkeypatch):
    _configure_model(monkeypatch)
    agent_config = _create_agent_config(client)
    task = prepare_confirmed_task(client)
    client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "rule_based"},
    )

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config=None):
            self.config = config

        def opening(self, test_case):
            return "真实模型开场白"

        def reply(self, test_case, user_message, *, history):
            return "真实模型回复"

    class FailingLLMUserSimulator:
        def __init__(self, model_client, test_case):
            pass

        def reply(self, user_turn_index, *, history):
            raise AIOutputValidationError("invalid user reply after retry")

        def should_stop(self, reply):
            return False

    import app.conversation_services as conversation_services

    monkeypatch.setattr(conversation_services, "SingleModelClient", FakeSingleModelClient)
    monkeypatch.setattr(conversation_services, "LLMUserSimulator", FailingLLMUserSimulator)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": agent_config["id"],
            "user_simulator_source": "llm_based",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["completed_count"] == 8
    assert body["failed_count"] == 0
    assert {item["user_simulator_source"] for item in body["conversations"]} == {"rule_based"}
    assert all("AI 用户模拟失败，已降级为规则基准测试。" in item["fallback_reason"] for item in body["conversations"])


def test_empty_llm_user_simulator_response_uses_precise_fallback_reason(client, monkeypatch):
    _configure_model(monkeypatch)
    agent_config = _create_agent_config(client)
    task = prepare_confirmed_task(client)
    client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "rule_based"},
    )

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config=None):
            self.config = config

        def opening(self, test_case):
            return "真实模型开场白"

        def reply(self, test_case, user_message, *, history):
            return "真实模型回复"

    class EmptyLLMUserSimulator:
        def __init__(self, model_client, test_case):
            pass

        def reply(self, user_turn_index, *, history):
            raise AIOutputValidationError("AI 用户模拟连续返回空内容，已使用规则用户模拟补齐。")

        def should_stop(self, reply):
            return False

    import app.conversation_services as conversation_services

    monkeypatch.setattr(conversation_services, "SingleModelClient", FakeSingleModelClient)
    monkeypatch.setattr(conversation_services, "LLMUserSimulator", EmptyLLMUserSimulator)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": agent_config["id"],
            "user_simulator_source": "llm_based",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["completed_count"] == 8
    assert body["failed_count"] == 0
    assert {item["user_simulator_source"] for item in body["conversations"]} == {"rule_based"}
    assert {
        item["fallback_reason"] for item in body["conversations"]
    } == {"AI 用户模拟连续返回空内容，已使用规则用户模拟补齐。"}


def test_product_conversation_mode_requires_configured_model_api(client, monkeypatch):
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    agent_config = _create_agent_config(client)
    task = prepare_confirmed_task(client)
    client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "rule_based"},
    )

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": agent_config["id"],
            "user_simulator_source": "llm_based",
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MODEL_API_NOT_CONFIGURED"
