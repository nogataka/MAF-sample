"""Provider abstractions for multi-vendor support."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from agent_framework import ChatAgent

ProviderName = str


@dataclass(slots=True)
class ProviderConfig:
    """Runtime configuration required to instantiate a provider."""

    api_key: str | None
    model: str | None
    endpoint: str | None = None
    deployment: str | None = None
    api_version: str | None = None
    temperature: float | None = None


class Provider(ABC):
    """Unified interface for building chat agents across providers."""

    name: ProviderName
    default_model: str
    available_models: Sequence[str]

    def __init__(self, name: ProviderName, default_model: str, available_models: Sequence[str]) -> None:
        self.name = name
        self.default_model = default_model
        self.available_models = tuple(available_models)

    @abstractmethod
    def create_agent(
        self,
        config: ProviderConfig,
        *,
        instructions: str,
        tools: Sequence[Any],
        middleware: Iterable,
        agent_name: str = "coding-agent",
    ) -> ChatAgent:
        """Construct a configured `ChatAgent` instance."""

    def resolve_model(self, requested: str | None) -> str:
        if requested:
            return requested
        return self.default_model


class ProviderRegistry:
    """Registry of supported providers."""

    def __init__(self) -> None:
        self._providers: dict[ProviderName, Provider] = {}

    def register(self, provider: Provider) -> None:
        self._providers[provider.name] = provider

    def get(self, name: ProviderName) -> Provider:
        try:
            return self._providers[name]
        except KeyError as exc:
            raise KeyError(f"Unknown provider '{name}'. Supported: {list(self._providers)}") from exc

    def all(self) -> Mapping[ProviderName, Provider]:
        return dict(self._providers)


registry = ProviderRegistry()

__all__ = ["Provider", "ProviderConfig", "ProviderRegistry", "registry", "ProviderName"]
