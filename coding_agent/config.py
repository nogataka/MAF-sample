"""Configuration helpers for the MAF coding agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

CONFIG_DIR = Path.home() / ".maf-coding-agent"
CONFIG_FILE = CONFIG_DIR / "config.json"


class AgentConfig(BaseModel):
    """Persisted configuration shared across CLI invocations."""

    model_config = ConfigDict(populate_by_name=True)

    anthropic_api_key: Optional[str] = Field(default=None, alias="anthropicApiKey")
    anthropic_model: Optional[str] = Field(default=None, alias="anthropicModel")
    anthropic_temperature: Optional[float] = Field(default=None, alias="anthropicTemperature")
    openai_api_key: Optional[str] = Field(default=None, alias="openaiApiKey")
    openai_model: Optional[str] = Field(default=None, alias="openaiModel")
    openai_temperature: Optional[float] = Field(default=None, alias="openaiTemperature")
    default_provider: Optional[str] = Field(default=None, alias="defaultProvider")
    azure_api_key: Optional[str] = Field(default=None, alias="azureApiKey")
    azure_endpoint: Optional[str] = Field(default=None, alias="azureEndpoint")
    azure_deployment: Optional[str] = Field(default=None, alias="azureDeployment")
    azure_api_version: Optional[str] = Field(default=None, alias="azureApiVersion")
    azure_temperature: Optional[float] = Field(default=None, alias="azureTemperature")

    def resolve_api_key(self, provider: str) -> Optional[str]:
        provider = provider.lower()
        if provider == "anthropic":
            return self.anthropic_api_key
        if provider == "openai":
            return self.openai_api_key
        if provider == "azure":
            return self.azure_api_key
        return None

    def resolve_model(self, provider: str, fallback: str) -> str:
        provider = provider.lower()
        if provider == "anthropic" and self.anthropic_model:
            return self.anthropic_model
        if provider == "openai" and self.openai_model:
            return self.openai_model
        if provider == "azure" and self.azure_deployment:
            return self.azure_deployment
        return fallback

    def resolve_temperature(self, provider: str, fallback: Optional[float] = None) -> Optional[float]:
        provider = provider.lower()
        if provider == "anthropic" and self.anthropic_temperature is not None:
            return self.anthropic_temperature
        if provider == "openai" and self.openai_temperature is not None:
            return self.openai_temperature
        if provider == "azure" and self.azure_temperature is not None:
            return self.azure_temperature
        return fallback

    def merge(self, **updates: Optional[str]) -> "AgentConfig":
        data = self.model_dump()
        data.update({k: v for k, v in updates.items() if v is not None})
        return AgentConfig(**data)


def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> AgentConfig:
    if not CONFIG_FILE.exists():
        return AgentConfig()

    try:
        raw = json.loads(CONFIG_FILE.read_text("utf-8"))
        return AgentConfig(**raw)
    except json.JSONDecodeError:
        # Backup the broken file and start fresh.
        backup_path = CONFIG_FILE.with_suffix(".bak")
        CONFIG_FILE.rename(backup_path)
        return AgentConfig()


def save_config(config: AgentConfig) -> None:
    ensure_config_dir()
    CONFIG_FILE.write_text(
        json.dumps(config.model_dump(by_alias=True, exclude_none=True), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


__all__ = [
    "AgentConfig",
    "CONFIG_DIR",
    "CONFIG_FILE",
    "ensure_config_dir",
    "load_config",
    "save_config",
]
