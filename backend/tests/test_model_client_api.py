def test_model_config_status_returns_unconfigured_without_api_key(client, monkeypatch):
    monkeypatch.delenv("MODEL_PROVIDER", raising=False)
    monkeypatch.delenv("MODEL_BASE_URL", raising=False)
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    monkeypatch.delenv("MODEL_NAME", raising=False)

    response = client.get("/api/v1/model-config/status")

    assert response.status_code == 200
    assert response.json() == {
        "configured": False,
        "provider": "openai_compatible",
        "base_url_configured": False,
        "model_name": None,
    }


def test_model_config_status_does_not_expose_api_key(client, monkeypatch):
    secret = "sk-test-secret-value"
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://model.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", secret)
    monkeypatch.setenv("MODEL_NAME", "demo-model")

    response = client.get("/api/v1/model-config/status")

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "configured": True,
        "provider": "openai_compatible",
        "base_url_configured": True,
        "model_name": "demo-model",
    }
    assert secret not in response.text
    assert "api_key" not in response.text.lower()


def test_model_config_test_calls_single_model_client_when_configured(
    client,
    monkeypatch,
):
    secret = "sk-test-secret-value"
    calls = []
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://model.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", secret)
    monkeypatch.setenv("MODEL_NAME", "demo-model")

    class FakeSingleModelClient:
        def __init__(self, config):
            calls.append(config)

        def test_connection(self):
            return "pong from model"

    import app.api as api

    monkeypatch.setattr(api, "SingleModelClient", FakeSingleModelClient)

    response = client.post("/api/v1/model-config/test")

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "configured": True,
        "success": True,
        "provider": "openai_compatible",
        "model_name": "demo-model",
        "message": "模型连接测试成功",
    }
    assert len(calls) == 1
    assert calls[0].api_key == secret
    assert secret not in response.text
    assert "api_key" not in response.text.lower()


def test_model_config_test_reports_unconfigured_without_api_key(client, monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://model.example.com/v1")
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    monkeypatch.setenv("MODEL_NAME", "demo-model")

    response = client.post("/api/v1/model-config/test")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MODEL_CONFIG_NOT_CONFIGURED"
    assert "api_key" not in response.text.lower()


def test_model_config_test_failure_does_not_expose_api_key(client, monkeypatch):
    secret = "sk-test-secret-value"
    monkeypatch.setenv("MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("MODEL_BASE_URL", "https://model.example.com/v1")
    monkeypatch.setenv("MODEL_API_KEY", secret)
    monkeypatch.setenv("MODEL_NAME", "demo-model")

    class FakeSingleModelClient:
        def __init__(self, config):
            self.config = config

        def test_connection(self):
            raise RuntimeError(f"upstream rejected credential {secret}")

    import app.api as api

    monkeypatch.setattr(api, "SingleModelClient", FakeSingleModelClient)

    response = client.post("/api/v1/model-config/test")

    assert response.status_code == 502
    body = response.json()
    assert body["error"]["code"] == "MODEL_CONNECTION_TEST_FAILED"
    assert "模型连接测试失败" in body["error"]["message"]
    assert secret not in response.text
    assert "api_key" not in response.text.lower()
