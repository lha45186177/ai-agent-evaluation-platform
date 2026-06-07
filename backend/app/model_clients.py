from dataclasses import dataclass
import os

import httpx

from app.errors import DomainError


@dataclass(frozen=True)
class ModelClientConfig:
    provider: str
    base_url: str | None
    api_key: str | None
    model_name: str | None
    timeout_seconds: float = 30.0
    system_prompt: str | None = None
    temperature: float = 0.2

    @property
    def configured(self) -> bool:
        return bool(
            self.provider == "openai_compatible"
            and self.base_url
            and self.api_key
            and self.model_name
        )


class ModelClientError(RuntimeError):
    pass


def get_model_client_config() -> ModelClientConfig:
    provider = os.getenv("MODEL_PROVIDER", "openai_compatible").strip() or "openai_compatible"
    base_url = _clean_env_value(os.getenv("MODEL_BASE_URL"))
    api_key = _clean_env_value(os.getenv("MODEL_API_KEY"))
    model_name = _clean_env_value(os.getenv("MODEL_NAME"))
    timeout_raw = os.getenv("MODEL_TIMEOUT_SECONDS", "30")
    try:
        timeout_seconds = float(timeout_raw)
    except ValueError:
        timeout_seconds = 30.0
    return ModelClientConfig(
        provider=provider,
        base_url=base_url,
        api_key=api_key,
        model_name=model_name,
        timeout_seconds=max(1.0, timeout_seconds),
    )


def model_config_status(config: ModelClientConfig | None = None) -> dict[str, object]:
    config = config or get_model_client_config()
    return {
        "configured": config.configured,
        "provider": config.provider,
        "base_url_configured": bool(config.base_url),
        "model_name": config.model_name,
    }


def ensure_model_configured(config: ModelClientConfig | None = None) -> ModelClientConfig:
    config = config or get_model_client_config()
    if config.provider != "openai_compatible":
        raise DomainError(
            "UNSUPPORTED_MODEL_PROVIDER",
            "当前仅支持 OpenAI-compatible Chat Completions API",
            status_code=400,
        )
    if not config.configured:
        raise DomainError(
            "MODEL_CONFIG_NOT_CONFIGURED",
            "后端未配置模型 API",
            status_code=409,
        )
    return config


def sanitize_model_error(message: str, api_key: str | None = None) -> str:
    if api_key:
        message = message.replace(api_key, "[redacted]")
    return message.replace("api_key", "credential").replace("API_KEY", "credential")


class SingleModelClient:
    source = "real_model"

    def __init__(self, config: ModelClientConfig | None = None):
        self.config = ensure_model_configured(config)

    def test_connection(self) -> str:
        return self._chat(
            [
                {"role": "system", "content": "You are a concise health check assistant."},
                {"role": "user", "content": "Reply with pong."},
            ]
        )

    def opening(self, test_case) -> str:
        return self._chat(
            [
                {"role": "system", "content": self._system_prompt(test_case)},
                {
                    "role": "user",
                    "content": "请生成本次外呼的第一句开场白，直接输出坐席话术。",
                },
            ]
        )

    def reply(self, test_case, user_message: str, *, history: list[dict[str, str]]) -> str:
        messages = [{"role": "system", "content": self._system_prompt(test_case)}]
        messages.extend(history)
        if not history or history[-1] != {"role": "user", "content": user_message}:
            messages.append({"role": "user", "content": user_message})
        return self._chat(messages)

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        timeout_seconds: float | None = None,
        response_format: dict[str, str] | None = None,
        max_tokens: int | None = None,
    ) -> str:
        return self._chat(
            messages,
            temperature=temperature,
            timeout_seconds=timeout_seconds,
            response_format=response_format,
            max_tokens=max_tokens,
        )

    def _chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        timeout_seconds: float | None = None,
        response_format: dict[str, str] | None = None,
        max_tokens: int | None = None,
    ) -> str:
        assert self.config.base_url is not None
        assert self.config.api_key is not None
        assert self.config.model_name is not None
        url = f"{self.config.base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self.config.model_name,
            "messages": messages,
            "temperature": self.config.temperature if temperature is None else temperature,
        }
        if response_format:
            payload["response_format"] = response_format
        if max_tokens:
            payload["max_tokens"] = max_tokens
        headers = {"Authorization": f"Bearer {self.config.api_key}"}
        try:
            with httpx.Client(timeout=timeout_seconds or self.config.timeout_seconds) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
        except Exception as error:
            raise ModelClientError(sanitize_model_error(str(error), self.config.api_key)) from error

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ModelClientError("模型响应格式不符合 Chat Completions 预期") from error
        if not isinstance(content, str) or not content.strip():
            raise ModelClientError("模型响应内容为空")
        return content.strip()

    def _system_prompt(self, test_case) -> str:
        task_name = getattr(getattr(test_case, "task", None), "name", "")
        task_instruction = getattr(getattr(test_case, "task", None), "raw_instruction", "")
        if self.config.system_prompt:
            return (
                f"{self.config.system_prompt}"
                f"\n任务名称：{task_name}"
                f"\n任务指令：{task_instruction}"
                f"\n测试用户类型：{test_case.user_type}"
                f"\n测试目标：{test_case.expected_agent_behavior}"
            )
        return (
            "你是被测外呼 Agent，请严格按照任务指令进行多轮外呼对话。"
            "只输出坐席下一句回复，不要输出分析、标签或 JSON。"
            f"\n任务名称：{task_name}"
            f"\n任务指令：{task_instruction}"
            f"\n测试用户类型：{test_case.user_type}"
            f"\n测试目标：{test_case.expected_agent_behavior}"
        )

def _clean_env_value(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None
