"""Environment loading helpers."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

from dotenv import load_dotenv


def load_env_candidates(candidates: Iterable[Path] | None = None) -> None:
    """Load .env-style files if they exist.

    We mirror the TypeScript sample by checking the current working directory,
    the project root, and its parent. The first existing file wins.
    """

    if candidates is None:
        cwd = Path.cwd()
        candidates = [
            cwd / ".env",
            cwd.parent / ".env",
            cwd.parent.parent / ".env",
        ]

    for path in candidates:
        if path is None:
            continue
        try:
            if path.exists() and path.is_file():
                load_dotenv(path, override=False)
                break
        except OSError:
            continue


def apply_provider_env(
    provider: str,
    api_key: str | None,
    *,
    endpoint: str | None = None,
    deployment: str | None = None,
    api_version: str | None = None,
    temperature: float | None = None,
) -> None:
    """Set process environment variables expected by SDKs."""

    if api_key:
        key = api_key.strip()
        if provider == "anthropic":
            os.environ.setdefault("ANTHROPIC_API_KEY", key)
        elif provider == "openai":
            os.environ.setdefault("OPENAI_API_KEY", key)
        elif provider == "azure":
            os.environ.setdefault("AZURE_OPENAI_API_KEY", key)

    if provider == "azure":
        if endpoint:
            os.environ.setdefault("AZURE_OPENAI_ENDPOINT", endpoint)
        if deployment:
            os.environ.setdefault("AZURE_OPENAI_DEPLOYMENT", deployment)
            os.environ.setdefault("AZURE_OPENAI_DEPLOYMENT_NAME", deployment)
            os.environ.setdefault("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME", deployment)
        if api_version:
            os.environ.setdefault("AZURE_OPENAI_API_VERSION", api_version)

    if temperature is not None:
        temp_str = str(temperature)
        if provider == "anthropic":
            os.environ.setdefault("ANTHROPIC_TEMPERATURE", temp_str)
        elif provider == "openai":
            os.environ.setdefault("OPENAI_TEMPERATURE", temp_str)
        elif provider == "azure":
            os.environ.setdefault("AZURE_OPENAI_TEMPERATURE", temp_str)


__all__ = ["load_env_candidates", "apply_provider_env"]
