"""Azure OpenAI provider implementation."""

from __future__ import annotations

import os
from typing import Any, Iterable, Sequence

from agent_framework import ChatAgent
from agent_framework.azure import AzureOpenAIChatClient

from .base import Provider, ProviderConfig, registry


class AzureOpenAIProvider(Provider):
    def __init__(self) -> None:
        super().__init__(
            name="azure",
            default_model="gpt-4o",
            available_models=(
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4.1",
                "gpt-35-turbo",
                "o4-mini",
                "o4-mini-high",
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
        endpoint = config.endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
        if not endpoint:
            raise ValueError(
                "Azure OpenAI endpointが設定されていません。configコマンドまたは AZURE_OPENAI_ENDPOINT で指定してください。"
            )

        deployment_name = (
            config.deployment
            or config.model
            or os.getenv("AZURE_OPENAI_DEPLOYMENT")
            or os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
        )
        if not deployment_name:
            raise ValueError(
                "Azure OpenAI のデプロイ名が設定されていません。configコマンドまたは AZURE_OPENAI_DEPLOYMENT(_NAME) で指定してください。"
            )

        api_key = config.api_key or os.getenv("AZURE_OPENAI_API_KEY")
        api_version = config.api_version or os.getenv("AZURE_OPENAI_API_VERSION")

        client_kwargs: dict[str, Any] = {
            "endpoint": endpoint,
            "deployment_name": deployment_name,
        }
        if api_key:
            client_kwargs["api_key"] = api_key
        else:  # APIキーが無い場合はAzure AD資格情報を試みる
            try:
                from azure.identity import DefaultAzureCredential  # type: ignore

                client_kwargs["credential"] = DefaultAzureCredential(exclude_interactive_browser_credential=False)
            except ImportError as exc:  # pragma: no cover - optional dependency
                raise ValueError(
                    "Azure OpenAI を利用するには API キーを設定するか azure-identity をインストールして資格情報を提供してください。"
                ) from exc
        if api_version:
            client_kwargs["api_version"] = api_version

        try:
            client = AzureOpenAIChatClient(**client_kwargs)
        except TypeError as exc:  # pragma: no cover - defensive error surface
            raise ValueError(
                "AzureOpenAIChatClient の初期化に失敗しました。SDKバージョンと引数名を確認してください。"
            ) from exc

        return ChatAgent(
            chat_client=client,
            name=agent_name,
            instructions=instructions,
            tools=list(tools),
            function_middleware=list(middleware),
            temperature=config.temperature,
        )


def register() -> None:
    registry.register(AzureOpenAIProvider())


register()

__all__ = ["AzureOpenAIProvider"]
