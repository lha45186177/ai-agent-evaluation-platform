from __future__ import annotations

import base64
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import DomainError
from app.model_clients import ModelClientConfig
from app.models import AgentConfig, Conversation, utc_now
from app.schemas import AgentConfigCreate, AgentConfigUpdate


SUPPORTED_AGENT_PROVIDER = "openai_compatible"
DEFAULT_WORKSPACE_ID = "default"


class AgentConfigService:
    def __init__(self, db: Session):
        self.db = db

    def create(self, payload: AgentConfigCreate) -> AgentConfig:
        self._validate_provider(payload.provider)
        agent_config = AgentConfig(
            name=payload.name,
            provider=payload.provider,
            base_url=str(payload.base_url).rstrip("/"),
            model_name=payload.model_name,
            api_key_encrypted=encrypt_secret(payload.api_key),
            system_prompt=payload.system_prompt,
            temperature=payload.temperature,
            timeout_seconds=payload.timeout_seconds,
            workspace_id=DEFAULT_WORKSPACE_ID,
        )
        self.db.add(agent_config)
        self.db.commit()
        self.db.refresh(agent_config)
        self._attach_usage_flag(agent_config)
        return agent_config

    def list(self, *, include_archived: bool = False) -> list[AgentConfig]:
        query = select(AgentConfig).where(AgentConfig.workspace_id == DEFAULT_WORKSPACE_ID)
        if not include_archived:
            query = query.where(AgentConfig.archived_at.is_(None))
        agent_configs = list(self.db.scalars(query.order_by(AgentConfig.created_at.desc())))
        for agent_config in agent_configs:
            self._attach_usage_flag(agent_config)
        return agent_configs

    def get(self, agent_id: str) -> AgentConfig:
        agent_config = self.db.get(AgentConfig, agent_id)
        if not agent_config or agent_config.workspace_id != DEFAULT_WORKSPACE_ID:
            raise DomainError("AGENT_CONFIG_NOT_FOUND", "被测 Agent 配置不存在", status_code=404)
        self._attach_usage_flag(agent_config)
        return agent_config

    def update(self, agent_id: str, payload: AgentConfigUpdate) -> AgentConfig:
        agent_config = self.get(agent_id)
        data = payload.model_dump(exclude_unset=True)
        if "provider" in data:
            self._validate_provider(data["provider"])
        if "base_url" in data:
            data["base_url"] = str(data["base_url"]).rstrip("/")
        api_key = data.pop("api_key", None)
        for key, value in data.items():
            setattr(agent_config, key, value)
        if api_key:
            agent_config.api_key_encrypted = encrypt_secret(api_key)
        self.db.commit()
        self.db.refresh(agent_config)
        self._attach_usage_flag(agent_config)
        return agent_config

    def archive(self, agent_id: str) -> AgentConfig:
        agent_config = self.get(agent_id)
        if agent_config.archived_at is None:
            agent_config.archived_at = utc_now()
            self.db.commit()
            self.db.refresh(agent_config)
        self._attach_usage_flag(agent_config)
        return agent_config

    def unarchive(self, agent_id: str) -> AgentConfig:
        agent_config = self.get(agent_id)
        if agent_config.archived_at is not None:
            agent_config.archived_at = None
            self.db.commit()
            self.db.refresh(agent_config)
        self._attach_usage_flag(agent_config)
        return agent_config

    def delete(self, agent_id: str) -> None:
        agent_config = self.get(agent_id)
        if self._used_in_history(agent_config.id):
            raise DomainError(
                "AGENT_CONFIG_IN_USE",
                "该 Agent 已被历史评测使用，不能删除。你可以停用它，避免后续误选。",
                status_code=409,
            )
        self.db.delete(agent_config)
        self.db.commit()

    def to_model_client_config(self, agent_id: str) -> ModelClientConfig:
        agent_config = self.get(agent_id)
        if agent_config.archived_at is not None:
            raise DomainError(
                "AGENT_CONFIG_ARCHIVED",
                "该 Agent 已停用，不能用于新的自动对话测试。",
                status_code=409,
            )
        self._validate_provider(agent_config.provider)
        return ModelClientConfig(
            provider=agent_config.provider,
            base_url=agent_config.base_url,
            api_key=decrypt_secret(agent_config.api_key_encrypted),
            model_name=agent_config.model_name,
            timeout_seconds=max(1.0, float(agent_config.timeout_seconds)),
            system_prompt=agent_config.system_prompt,
            temperature=float(agent_config.temperature),
        )

    def _validate_provider(self, provider: str) -> None:
        if provider != SUPPORTED_AGENT_PROVIDER:
            raise DomainError(
                "UNSUPPORTED_AGENT_PROVIDER",
                "当前仅支持 OpenAI-compatible Chat Completions API",
                status_code=400,
            )

    def _attach_usage_flag(self, agent_config: AgentConfig) -> None:
        agent_config.used_in_history = self._used_in_history(agent_config.id)

    def _used_in_history(self, agent_id: str) -> bool:
        return bool(
            self.db.scalar(
                select(Conversation.id)
                .where(Conversation.agent_config_id == agent_id)
                .limit(1)
            )
        )


def encrypt_secret(value: str) -> str:
    raw = value.encode("utf-8")
    key = _secret_key()
    encrypted = bytes(byte ^ key[index % len(key)] for index, byte in enumerate(raw))
    return base64.urlsafe_b64encode(encrypted).decode("ascii")


def decrypt_secret(value: str) -> str:
    encrypted = base64.urlsafe_b64decode(value.encode("ascii"))
    key = _secret_key()
    raw = bytes(byte ^ key[index % len(key)] for index, byte in enumerate(encrypted))
    return raw.decode("utf-8")


def _secret_key() -> bytes:
    secret = os.getenv("AGENT_CONFIG_SECRET", "local-agent-config-secret")
    return secret.encode("utf-8") or b"local-agent-config-secret"
