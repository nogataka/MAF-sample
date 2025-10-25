"""Command line entrypoint for the MAF coding agent."""

from __future__ import annotations

import asyncio
import os
from typing import Optional

import typer
from rich.console import Console
from rich.prompt import Prompt
from rich.theme import Theme

from .agent import AgentRuntime, create_runtime, list_available_models
from .config import AgentConfig, load_config, save_config
from .providers import registry
from .utils.env import load_env_candidates

custom_theme = Theme({
    "assistant": "cyan",
    "user": "magenta",
    "info": "dim",
    "warning": "yellow",
    "error": "bold red",
})

console = Console(theme=custom_theme)
load_env_candidates()

app = typer.Typer(add_completion=False, help="Microsoft Agent Framework coding agent CLI")


def _select_provider(config: AgentConfig, provider: Optional[str]) -> str:
    if provider:
        if provider not in registry.all():
            raise typer.BadParameter(f"Unknown provider '{provider}'. Use one of {list(registry.all().keys())}.")
        return provider
    if config.default_provider:
        return config.default_provider

    choices = sorted(registry.all().keys())
    console.print("[info]Select provider:[/info]")
    for index, name in enumerate(choices, start=1):
        console.print(f"  {index}. {name}")
    selection = Prompt.ask("Provider", choices=[str(i) for i in range(1, len(choices) + 1)])
    return choices[int(selection) - 1]


def _prompt_optional_float(message: str, current: Optional[float]) -> Optional[float]:
    while True:
        default = "" if current is None else str(current)
        value = typer.prompt(message, default=default, show_default=bool(default))
        value = value.strip()
        if not value:
            return None
        try:
            return float(value)
        except ValueError:
            console.print("[error]数値として解釈できません。再入力してください。")


async def _interactive_chat(runtime: AgentRuntime) -> None:
    console.print("[info]Interactive mode. Type /reset to clear history, /exit to quit.[/info]")
    while True:
        try:
            message = Prompt.ask("[user]You[/user]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[info]Goodbye![/info]")
            return

        if not message.strip():
            continue
        if message.strip().lower() in {"/exit", "exit", ":q"}:
            console.print("[info]Session ended.[/info]")
            return
        if message.strip().lower() in {"/reset", "reset"}:
            runtime.reset()
            console.print("[info]Conversation reset.[/info]")
            continue

        try:
            reply = await runtime.run(message)
        except Exception as exc:  # pragma: no cover - runtime errors
            console.print(f"[error]Execution failed:[/error] {exc}")
            continue

        if reply:
            console.print(f"[assistant]{reply}[/assistant]")
        else:
            console.print("[warning]No textual response produced.[/warning]")


def _create_runtime(provider_name: str, *, config: AgentConfig, model: Optional[str], temperature: Optional[float]) -> AgentRuntime:
    return create_runtime(
        provider_name,
        config=config,
        console=console,
        model_override=model,
        temperature=temperature,
    )


@app.command()
def chat(
    message: Optional[str] = typer.Argument(None, help="Optional one-shot message"),
    provider: Optional[str] = typer.Option(None, "--provider", "-p", help="Provider key"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Model identifier"),
    temperature: Optional[float] = typer.Option(None, "--temperature", help="Sampling temperature override"),
) -> None:
    """Start an interactive chat session (default command)."""

    config = load_config()
    provider_name = _select_provider(config, provider)
    runtime = _create_runtime(provider_name, config=config, model=model, temperature=temperature)

    if message:
        async def oneshot() -> None:
            reply = await runtime.run(message)
            if reply:
                console.print(f"[assistant]{reply}[/assistant]")
        asyncio.run(oneshot())
        return

    asyncio.run(_interactive_chat(runtime))


@app.command()
def run(
    message: str = typer.Argument(..., help="Single message to run"),
    provider: Optional[str] = typer.Option(None, "--provider", "-p", help="Provider key"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Model identifier"),
    temperature: Optional[float] = typer.Option(None, "--temperature", help="Sampling temperature override"),
) -> None:
    """Execute a single request and print the response."""

    config = load_config()
    provider_name = _select_provider(config, provider)
    runtime = _create_runtime(provider_name, config=config, model=model, temperature=temperature)

    async def oneshot() -> None:
        reply = await runtime.run(message)
        if reply:
            console.print(f"[assistant]{reply}[/assistant]")

    asyncio.run(oneshot())


@app.command()
def config(
    provider: Optional[str] = typer.Option(None, "--provider", "-p", help="Limit configuration to a provider"),
    default_provider: Optional[str] = typer.Option(None, "--set-default", help="Set default provider"),
) -> None:
    """Configure API keys and defaults."""

    cfg = load_config()

    targets = [provider] if provider else ["anthropic", "openai", "azure"]
    for target in targets:
        if target == "anthropic":
            existing = cfg.anthropic_api_key or ""
            key = typer.prompt("Anthropic API key", default=existing, hide_input=True, show_default=bool(existing))
            cfg.anthropic_api_key = key.strip() or None
            model = typer.prompt(
                "Anthropic default model",
                default=cfg.anthropic_model or registry.get("anthropic").default_model,
                show_default=True,
            )
            cfg.anthropic_model = model.strip()
            cfg.anthropic_temperature = _prompt_optional_float(
                "Anthropic default temperature (空で標準値)",
                cfg.anthropic_temperature,
            )
        elif target == "openai":
            existing = cfg.openai_api_key or ""
            key = typer.prompt("OpenAI API key", default=existing, hide_input=True, show_default=bool(existing))
            cfg.openai_api_key = key.strip() or None
            model = typer.prompt(
                "OpenAI default model",
                default=cfg.openai_model or registry.get("openai").default_model,
                show_default=True,
            )
            cfg.openai_model = model.strip()
            cfg.openai_temperature = _prompt_optional_float(
                "OpenAI default temperature (空で標準値)",
                cfg.openai_temperature,
            )
        elif target == "azure":
            existing_key = cfg.azure_api_key or ""
            key = typer.prompt(
                "Azure OpenAI API key (Enterで環境変数を利用)",
                default=existing_key,
                hide_input=True,
                show_default=bool(existing_key),
            )
            cfg.azure_api_key = key.strip() or None
            existing_endpoint = cfg.azure_endpoint or os.getenv("AZURE_OPENAI_ENDPOINT", "")
            endpoint = typer.prompt(
                "Azure OpenAI endpoint (https://<resource>.openai.azure.com)",
                default=existing_endpoint,
                show_default=bool(existing_endpoint),
            )
            cfg.azure_endpoint = endpoint.strip() or None
            existing_deployment = cfg.azure_deployment or os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
            deployment = typer.prompt(
                "Azure OpenAI deployment name",
                default=existing_deployment,
                show_default=bool(existing_deployment),
            )
            cfg.azure_deployment = deployment.strip() or None
            existing_version = cfg.azure_api_version or os.getenv("AZURE_OPENAI_API_VERSION", "2024-05-01-preview")
            api_version = typer.prompt(
                "Azure OpenAI API version",
                default=existing_version,
                show_default=True,
            )
            cfg.azure_api_version = api_version.strip() or None
            cfg.azure_temperature = _prompt_optional_float(
                "Azure OpenAI default temperature (空で標準値)",
                cfg.azure_temperature,
            )

    if default_provider:
        cfg.default_provider = default_provider
    elif not cfg.default_provider:
        cfg.default_provider = Prompt.ask(
            "Default provider",
            choices=["anthropic", "openai", "azure", "ask"],
            default="ask",
        )
        if cfg.default_provider == "ask":
            cfg.default_provider = None

    save_config(cfg)
    console.print("[info]Configuration saved.[/info]")


@app.command()
def models(provider: Optional[str] = typer.Option(None, "--provider", "-p", help="Provider key")) -> None:
    """List available models for a provider."""

    config = load_config()
    provider_name = _select_provider(config, provider)
    available = list_available_models(provider_name)
    default_model = registry.get(provider_name).default_model
    console.print(f"[info]Models for {provider_name}:[/info]")
    for model_name in available:
        suffix = " (default)" if model_name == default_model else ""
        console.print(f"  - {model_name}{suffix}")


if __name__ == "__main__":
    app()
