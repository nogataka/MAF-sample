"""OpenAI provider implementation."""

from __future__ import annotations

from typing import Iterable, Sequence

from agent_framework import ChatAgent
from agent_framework.openai import OpenAIChatClient

from .base import Provider, ProviderConfig, registry


class OpenAIProvider(Provider):
    def __init__(self) -> None:
        super().__init__(
            name="openai",
            default_model="gpt-4o-mini",
            available_models=(
                "gpt-5",
                "gpt-5-mini",
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4.1",
                "gpt-4-turbo",
                "gpt-3.5-turbo",
            ),
        )

    def create_agent(
        self,
        config: ProviderConfig,
        *,
        instructions: str,
        tools: Sequence,
        middleware: Iterable,
        agent_name: str = "coding-agent",
    ) -> ChatAgent:
        model_id = self.resolve_model(config.model)
        client_kwargs = {"model_id": model_id}
        if config.api_key:
            client_kwargs["api_key"] = config.api_key

        client = OpenAIChatClient(**client_kwargs)
        return ChatAgent(
            chat_client=client,
            name=agent_name,
            instructions=instructions,
            tools=list(tools),
            function_middleware=list(middleware),
            temperature=config.temperature,
        )


def register() -> None:
    registry.register(OpenAIProvider())


register()

__all__ = ["OpenAIProvider"]
