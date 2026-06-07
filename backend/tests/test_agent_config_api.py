from test_sprint2_api import prepare_confirmed_task


def _agent_payload(**overrides):
    payload = {
        "name": "DeepSeek Target Agent",
        "provider": "openai_compatible",
        "base_url": "https://api.deepseek.com",
        "model_name": "deepseek-v4-flash",
        "api_key": "sk-target-secret-value",
        "system_prompt": "你是被测外呼 Agent，请严格按任务指令回复。",
        "temperature": 0.2,
        "timeout_seconds": 30,
    }
    payload.update(overrides)
    return payload


def _create_agent_config(client, **overrides):
    response = client.post("/api/v1/agent-configs", json=_agent_payload(**overrides))
    assert response.status_code == 201
    return response.json()


def _prepare_task_with_test_cases(client):
    task = prepare_confirmed_task(client)
    client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate",
        json={"test_case_source": "rule_based"},
    )
    return task


def test_can_create_agent_config_without_returning_plain_api_key(client):
    secret = "sk-target-secret-value"

    response = client.post("/api/v1/agent-configs", json=_agent_payload(api_key=secret))

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "DeepSeek Target Agent"
    assert body["provider"] == "openai_compatible"
    assert body["base_url"] == "https://api.deepseek.com"
    assert body["model_name"] == "deepseek-v4-flash"
    assert body["api_key_configured"] is True
    assert secret not in response.text
    assert "api_key" not in response.text.lower().replace("api_key_configured", "")


def test_get_agent_config_does_not_return_plain_api_key(client):
    secret = "sk-target-secret-value"
    created = _create_agent_config(client, api_key=secret)

    detail_response = client.get(f"/api/v1/agent-configs/{created['id']}")
    list_response = client.get("/api/v1/agent-configs")

    assert detail_response.status_code == 200
    assert list_response.status_code == 200
    assert detail_response.json()["api_key_configured"] is True
    assert list_response.json()[0]["api_key_configured"] is True
    assert secret not in detail_response.text
    assert secret not in list_response.text
    assert "api_key_encrypted" not in detail_response.text
    assert "api_key_encrypted" not in list_response.text


def test_agent_config_connection_test_calls_selected_agent_config(client, monkeypatch):
    secret = "sk-target-secret-value"
    created = _create_agent_config(client, api_key=secret)
    calls = []

    class FakeSingleModelClient:
        def __init__(self, config):
            calls.append(config)

        def test_connection(self):
            return "pong from target agent"

    import app.api as api

    monkeypatch.setattr(api, "SingleModelClient", FakeSingleModelClient)

    response = client.post(f"/api/v1/agent-configs/{created['id']}/test")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["model_name"] == "deepseek-v4-flash"
    assert len(calls) == 1
    assert calls[0].api_key == secret
    assert calls[0].base_url == "https://api.deepseek.com"
    assert calls[0].model_name == "deepseek-v4-flash"
    assert secret not in response.text


def test_update_agent_config_edits_fields_without_returning_plain_api_key(client):
    secret = "sk-target-secret-value"
    created = _create_agent_config(client, api_key=secret)

    response = client.patch(
        f"/api/v1/agent-configs/{created['id']}",
        json={
            "name": "Updated Target Agent",
            "base_url": "https://target.example.com/v1/",
            "model_name": "updated-model",
            "system_prompt": "你是更新后的被测 Agent。",
            "temperature": 0.6,
            "timeout_seconds": 45,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Updated Target Agent"
    assert body["base_url"] == "https://target.example.com/v1"
    assert body["model_name"] == "updated-model"
    assert body["system_prompt"] == "你是更新后的被测 Agent。"
    assert body["temperature"] == 0.6
    assert body["timeout_seconds"] == 45
    assert body["api_key_configured"] is True
    assert secret not in response.text
    assert "api_key_encrypted" not in response.text


def test_update_agent_config_without_api_key_preserves_existing_secret(client, monkeypatch):
    secret = "test-original-target-secret"
    created = _create_agent_config(client, api_key=secret)
    calls = []

    class FakeSingleModelClient:
        def __init__(self, config):
            calls.append(config)

        def test_connection(self):
            return "pong"

    import app.api as api

    monkeypatch.setattr(api, "SingleModelClient", FakeSingleModelClient)

    update_response = client.patch(
        f"/api/v1/agent-configs/{created['id']}",
        json={"name": "Keep Existing Secret"},
    )
    test_response = client.post(f"/api/v1/agent-configs/{created['id']}/test")

    assert update_response.status_code == 200
    assert test_response.status_code == 200
    assert calls[0].api_key == secret
    assert secret not in update_response.text
    assert secret not in test_response.text


def test_update_agent_config_with_new_api_key_rotates_secret_without_returning_plaintext(client, monkeypatch):
    original_secret = "test-original-target-secret"
    new_secret = "test-new-target-secret"
    created = _create_agent_config(client, api_key=original_secret)
    calls = []

    class FakeSingleModelClient:
        def __init__(self, config):
            calls.append(config)

        def test_connection(self):
            return "pong"

    import app.api as api

    monkeypatch.setattr(api, "SingleModelClient", FakeSingleModelClient)

    update_response = client.patch(
        f"/api/v1/agent-configs/{created['id']}",
        json={"api_key": new_secret},
    )
    test_response = client.post(f"/api/v1/agent-configs/{created['id']}/test")

    assert update_response.status_code == 200
    assert test_response.status_code == 200
    assert calls[0].api_key == new_secret
    assert original_secret not in update_response.text
    assert new_secret not in update_response.text
    assert "api_key_encrypted" not in update_response.text


def test_archive_agent_hides_it_from_default_list_and_include_archived_returns_it(client):
    active = _create_agent_config(client, name="Active Agent")
    archived = _create_agent_config(client, name="Archived Agent")

    archive_response = client.patch(f"/api/v1/agent-configs/{archived['id']}/archive")
    default_list = client.get("/api/v1/agent-configs")
    full_list = client.get("/api/v1/agent-configs?include_archived=true")

    assert archive_response.status_code == 200
    assert archive_response.json()["archived_at"] is not None
    assert [item["id"] for item in default_list.json()] == [active["id"]]
    assert {item["id"] for item in full_list.json()} == {active["id"], archived["id"]}
    archived_item = next(item for item in full_list.json() if item["id"] == archived["id"])
    assert archived_item["archived_at"] is not None


def test_unarchive_agent_restores_it_to_default_list(client):
    created = _create_agent_config(client)
    client.patch(f"/api/v1/agent-configs/{created['id']}/archive")

    response = client.patch(f"/api/v1/agent-configs/{created['id']}/unarchive")
    default_list = client.get("/api/v1/agent-configs")

    assert response.status_code == 200
    assert response.json()["archived_at"] is None
    assert {item["id"] for item in default_list.json()} == {created["id"]}


def test_archived_agent_cannot_be_used_for_new_conversation_runs(client, monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://judge.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "internal-judge-key")
    monkeypatch.setenv("MODEL_NAME", "judge-model")
    created = _create_agent_config(client)
    client.patch(f"/api/v1/agent-configs/{created['id']}/archive")
    task = _prepare_task_with_test_cases(client)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": created["id"],
            "user_simulator_source": "rule_based",
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "AGENT_CONFIG_ARCHIVED"


def test_unused_agent_config_can_be_deleted_without_returning_secret(client):
    secret = "test-unused-target-secret"
    created = _create_agent_config(client, api_key=secret)

    response = client.delete(f"/api/v1/agent-configs/{created['id']}")
    detail_response = client.get(f"/api/v1/agent-configs/{created['id']}")

    assert response.status_code == 204
    assert response.text == ""
    assert detail_response.status_code == 404
    assert secret not in response.text


def test_used_agent_config_cannot_be_deleted_and_history_remains(client, monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://judge.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "internal-judge-key")
    monkeypatch.setenv("MODEL_NAME", "judge-model")
    created = _create_agent_config(client)
    task = _prepare_task_with_test_cases(client)

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config):
            self.config = config

        def opening(self, test_case):
            return "target agent opening"

        def reply(self, test_case, user_message, *, history):
            return "target agent reply"

    import app.conversation_services as conversation_services

    monkeypatch.setattr(conversation_services, "SingleModelClient", FakeSingleModelClient)

    run_response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": created["id"],
            "user_simulator_source": "rule_based",
        },
    )
    delete_response = client.delete(f"/api/v1/agent-configs/{created['id']}")
    conversations_response = client.get(f"/api/v1/evaluation-tasks/{task['id']}/conversations")

    assert run_response.status_code == 201
    assert delete_response.status_code == 409
    assert delete_response.json()["error"]["code"] == "AGENT_CONFIG_IN_USE"
    assert conversations_response.status_code == 200
    assert len(conversations_response.json()) == 8
    assert "api_key_encrypted" not in delete_response.text


def test_run_real_model_requires_agent_config_id(client, monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://judge.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "internal-judge-key")
    monkeypatch.setenv("MODEL_NAME", "judge-model")
    task = _prepare_task_with_test_cases(client)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "user_simulator_source": "rule_based",
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "AGENT_CONFIG_REQUIRED"


def test_run_real_model_rejects_unknown_agent_config_id(client, monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://judge.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "internal-judge-key")
    monkeypatch.setenv("MODEL_NAME", "judge-model")
    task = _prepare_task_with_test_cases(client)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": "missing-agent-config-id",
            "user_simulator_source": "rule_based",
        },
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "AGENT_CONFIG_NOT_FOUND"


def test_run_real_model_uses_selected_agent_config_instead_of_environment(client, monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://judge.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "internal-judge-key")
    monkeypatch.setenv("MODEL_NAME", "judge-model")
    created = _create_agent_config(
        client,
        base_url="https://target-agent.example.com/v1",
        model_name="target-agent-model",
        api_key="target-agent-secret",
    )
    task = _prepare_task_with_test_cases(client)
    configs = []

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config):
            configs.append(config)

        def opening(self, test_case):
            return "target agent opening"

        def reply(self, test_case, user_message, *, history):
            return "target agent reply"

    import app.conversation_services as conversation_services

    monkeypatch.setattr(conversation_services, "SingleModelClient", FakeSingleModelClient)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": created["id"],
            "user_simulator_source": "rule_based",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["completed_count"] == 8
    assert {item["agent_source"] for item in body["conversations"]} == {"real_model"}
    assert configs
    assert {config.base_url for config in configs} == {"https://target-agent.example.com/v1"}
    assert {config.model_name for config in configs} == {"target-agent-model"}
    assert {config.api_key for config in configs} == {"target-agent-secret"}


def test_target_agent_failure_marks_current_conversation_failed_and_continues(client, monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://judge.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", "internal-judge-key")
    monkeypatch.setenv("MODEL_NAME", "judge-model")
    created = _create_agent_config(client)
    task = _prepare_task_with_test_cases(client)

    class FakeSingleModelClient:
        source = "real_model"

        def __init__(self, config):
            self.config = config

        def opening(self, test_case):
            return "target agent opening"

        def reply(self, test_case, user_message, *, history):
            if test_case.test_case_key == "TC08":
                raise RuntimeError("target agent timeout")
            return "target agent reply"

    import app.conversation_services as conversation_services

    monkeypatch.setattr(conversation_services, "SingleModelClient", FakeSingleModelClient)

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={
            "runs_per_case": 1,
            "agent_source": "real_model",
            "agent_config_id": created["id"],
            "user_simulator_source": "rule_based",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["completed_count"] == 7
    assert body["failed_count"] == 1
    failed = [item for item in body["conversations"] if item["status"] == "failed"]
    assert failed[0]["test_case_key"] == "TC08"
    assert failed[0]["failure_reason"] == "target agent timeout"
