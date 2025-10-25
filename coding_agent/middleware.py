"""Middleware utilities for logging tool activity."""

from __future__ import annotations

from typing import Any

from agent_framework import FunctionMiddleware
from agent_framework import FunctionInvocationContext
from rich.console import Console
from rich.panel import Panel


class ToolLoggingMiddleware(FunctionMiddleware):
    """Emit structured logs whenever a tool is invoked."""

    def __init__(self, console: Console | None = None) -> None:
        self._console = console or Console()

    async def process(  # type: ignore[override]
        self,
        context: FunctionInvocationContext,
        next: Any,
    ) -> None:
        tool_name = getattr(context.function, "name", "tool")
        arguments = getattr(context, "arguments", {})
        self._console.print(
            Panel.fit(
                repr(arguments),
                title=f"[yellow]Tool call[/yellow] {tool_name}",
                border_style="yellow",
            )
        )
        try:
            await next(context)
        except Exception as exc:  # pragma: no cover - logging path
            self._console.print(f"[red]Tool {tool_name} failed:[/red] {exc}")
            raise

        result = getattr(context, "result", None)
        preview = str(result)
        if len(preview) > 500:
            preview = preview[:500] + "…"
        if preview.strip():
            self._console.print(
                Panel.fit(
                    preview,
                    title=f"[green]Tool result[/green] {tool_name}",
                    border_style="green",
                )
            )


__all__ = ["ToolLoggingMiddleware"]
