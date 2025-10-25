"""High-level wrapper around `ChatAgent` for CLI usage."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from agent_framework import AgentThread, ChatAgent
from rich.console import Console

from .config import AgentConfig
from .middleware import ToolLoggingMiddleware
from .providers import ProviderConfig as RuntimeProviderConfig
from .providers import registry
from .tools import DEFAULT_TOOLS
from .utils.env import apply_provider_env

_API_KEY_ENV = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "azure": "AZURE_OPENAI_API_KEY",
}

_TEMP_ENV = {
    "anthropic": "ANTHROPIC_TEMPERATURE",
    "openai": "OPENAI_TEMPERATURE",
    "azure": "AZURE_OPENAI_TEMPERATURE",
}


def _env_api_key(provider: str) -> Optional[str]:
    var = _API_KEY_ENV.get(provider)
    if not var:
        return None
    value = os.getenv(var)
    return value.strip() if value else None


def _env_temperature(provider: str) -> Optional[float]:
    var = _TEMP_ENV.get(provider)
    if not var:
        return None
    raw = os.getenv(var)
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None

_SYSTEM_PROMPT = """
You are an AI coding assistant embedded in a developer CLI.

Responsibilities:
- Understand the user's software engineering goals before acting.
- Think step-by-step and describe your plan before making changes.
- Prefer reading files before editing them; never guess.
- Use the available tools for filesystem inspection, editing, searching, shell commands, and TODO tracking.
- Produce high-quality, maintainable, and secure code that follows project conventions.
- Highlight blockers or missing context instead of fabricating answers.
- When you modify files, summarise the change and include short explanations only if they aid understanding.
- Keep TODOs up to date for follow-up work.

Always reflect Microsoft Agent Framework best practices and the AI駆動開発 guidelines.
""".strip()


@dataclass(slots=True)
class AgentRuntime:
    chat_agent: ChatAgent
    thread: AgentThread
    provider_name: str

    async def run(self, message: str) -> str:
        response = await self.chat_agent.run(message, thread=self.thread)
        text = getattr(response, "text", None)
        if text:
            return text
        # Fall back to string conversion if the response is structured differently.
        return str(response)

    def reset(self) -> None:
        self.thread = AgentThread()


def create_runtime(
    provider_name: str,
    *,
    config: AgentConfig,
    console: Console,
    model_override: Optional[str] = None,
    temperature: Optional[float] = None,
) -> AgentRuntime:
    provider = registry.get(provider_name)

    api_key = config.resolve_api_key(provider_name) or _env_api_key(provider_name)

    azure_endpoint = config.azure_endpoint if provider_name == "azure" else None
    resolved_model = model_override or config.resolve_model(provider_name, provider.default_model)
    azure_deployment = None
    azure_api_version = None
    if provider_name == "azure":
        azure_deployment = config.azure_deployment or resolved_model
        azure_api_version = config.azure_api_version

    config_temperature = config.resolve_temperature(provider_name)

    apply_provider_env(
        provider_name,
        api_key,
        endpoint=azure_endpoint,
        deployment=azure_deployment,
        api_version=azure_api_version,
        temperature=config_temperature,
    )

    env_temperature = _env_temperature(provider_name)
    resolved_temperature = (
        temperature
        if temperature is not None
        else config_temperature
        if config_temperature is not None
        else env_temperature
    )

    runtime_config = RuntimeProviderConfig(
        api_key=api_key,
        model=resolved_model,
        endpoint=azure_endpoint,
        deployment=azure_deployment,
        api_version=azure_api_version,
        temperature=resolved_temperature,
    )

    middleware = [ToolLoggingMiddleware(console)]

    chat_agent = provider.create_agent(
        runtime_config,
        instructions=_SYSTEM_PROMPT,
        tools=DEFAULT_TOOLS,
        middleware=middleware,
        agent_name="maf-coding-agent",
    )

    return AgentRuntime(chat_agent=chat_agent, thread=AgentThread(), provider_name=provider_name)


def list_available_models(provider_name: str) -> list[str]:
    provider = registry.get(provider_name)
    return list(provider.available_models)


__all__ = ["AgentRuntime", "create_runtime", "list_available_models"]
