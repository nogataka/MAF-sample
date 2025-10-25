"""Provider registry exposed for CLI usage."""

from .base import Provider, ProviderConfig, ProviderRegistry, ProviderName, registry
from . import openai as _openai  # noqa: F401  # ensure registration side effects
from . import anthropic as _anthropic  # noqa: F401
from . import azure as _azure  # noqa: F401
from .openai import OpenAIProvider
from .anthropic import AnthropicProvider
from .azure import AzureOpenAIProvider

__all__ = [
    "Provider",
    "ProviderConfig",
    "ProviderRegistry",
    "ProviderName",
    "OpenAIProvider",
    "AnthropicProvider",
    "AzureOpenAIProvider",
    "registry",
]
