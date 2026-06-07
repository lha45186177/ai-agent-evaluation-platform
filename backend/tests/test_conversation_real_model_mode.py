from test_sprint2_api import prepare_confirmed_task


def _configure_model(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://model.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "test-only-key")
    monkeypatch.setenv("MODEL_NAME", "demo-model")


def _prepare_task_with_test_cases(client):
    task = prepare_confirmed_task(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")
    return task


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


def test_run_conversations_defaults_to_mock_agent(client):
    task = _prepare_task_with_test_cases(client)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={"runs_per_case": 1},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["planned_count"] == 8
    assert body["completed_count"] == 8
    assert body["failed_count"] == 0
    assert {item["agent_source"] for item in body["conversations"]} == {"mock"}
    first_turn = body["conversations"][0]["turns"][0]
    assert first_turn["speaker"] == "agent"
    assert first_turn["content"].startswith("[mock] ")


def test_run_conversations_with_real_model_calls_single_model_client(
    client,
    monkeypatch,
):
    _configure_model(monkeypatch)
    task = _prepare_task_with_test_cases(client)
    agent_config = _create_agent_config(client)
    calls = []

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config):
            self.config = config

        def opening(self, test_case):
            calls.append(("opening", test_case.test_case_key))
            return "真实模型开场白"

        def reply(self, test_case, user_message, *, history):
            calls.append(("reply", test_case.test_case_key, user_message, len(history)))
            return f"真实模型回复：{user_message}"

    import app.conversation_services as conversation_services

    monkeypatch.setattr(
        conversation_services,
        "SingleModelClient",
        FakeSingleModelClient,
    )

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": agent_config["id"],
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["planned_count"] == 8
    assert body["completed_count"] == 8
    assert body["failed_count"] == 0
    assert {item["agent_source"] for item in body["conversations"]} == {"real_model"}
    assert calls
    first = body["conversations"][0]
    assert first["turns"][0]["content"] == "真实模型开场白"
    assert any(turn["content"].startswith("真实模型回复：") for turn in first["turns"])


def test_real_model_failure_marks_conversation_failed_with_failure_reason(
    client,
    monkeypatch,
):
    _configure_model(monkeypatch)
    task = _prepare_task_with_test_cases(client)
    agent_config = _create_agent_config(client)

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config):
            self.config = config

        def opening(self, test_case):
            raise RuntimeError("upstream timeout with safe message")

        def reply(self, test_case, user_message, *, history):
            return f"真实模型回复：{user_message}"

    import app.conversation_services as conversation_services

    monkeypatch.setattr(
        conversation_services,
        "SingleModelClient",
        FakeSingleModelClient,
    )

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": agent_config["id"],
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["planned_count"] == 8
    assert body["completed_count"] == 0
    assert body["failed_count"] == 8
    assert {item["agent_source"] for item in body["conversations"]} == {"real_model"}
    assert all(item["status"] == "failed" for item in body["conversations"])
    assert all(
        item["failure_reason"] == "upstream timeout with safe message"
        for item in body["conversations"]
    )


def test_single_real_model_failure_does_not_stop_batch(client, monkeypatch):
    _configure_model(monkeypatch)
    task = _prepare_task_with_test_cases(client)
    agent_config = _create_agent_config(client)

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config):
            self.config = config

        def opening(self, test_case):
            return f"真实模型开场白 {test_case.test_case_key}"

        def reply(self, test_case, user_message, *, history):
            if test_case.test_case_key == "TC08":
                raise RuntimeError("single conversation failed")
            return f"真实模型回复：{user_message}"

    import app.conversation_services as conversation_services

    monkeypatch.setattr(
        conversation_services,
        "SingleModelClient",
        FakeSingleModelClient,
    )

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": agent_config["id"],
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["planned_count"] == 8
    assert body["completed_count"] == 7
    assert body["failed_count"] == 1
    failed = [item for item in body["conversations"] if item["status"] == "failed"]
    completed = [item for item in body["conversations"] if item["status"] == "completed"]
    assert len(failed) == 1
    assert failed[0]["test_case_key"] == "TC08"
    assert failed[0]["failure_reason"] == "single conversation failed"
    assert len(completed) == 7
