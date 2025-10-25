"""Shell command execution tool."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

from agent_framework import ai_function

_DANGEROUS_PATTERNS = [
    "rm -rf /",
    "mkfs",
    "dd if=",
    ":(){",
    "sudo rm",
    "chmod -R 777 /",
    "shutdown",
]


async def _run_shell(command: str, cwd: Path, timeout: int) -> tuple[str, str, int]:
    process = await asyncio.create_subprocess_shell(
        command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=str(cwd),
    )
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        process.kill()
        raise TimeoutError(f"Command timed out after {timeout} seconds")

    return stdout.decode("utf-8", errors="ignore"), stderr.decode("utf-8", errors="ignore"), process.returncode


@ai_function(
    name="execute_command",
    description="Execute a shell command with guardrails and capture output.",
)
async def execute_command(
    command: Annotated[str, "Shell command to execute"],
    working_directory: Annotated[str | None, "Directory the command should run in"] = None,
    timeout_seconds: Annotated[int, "Maximum time before termination"] = 30,
) -> str:
    """Execute a bounded shell command and capture stdout/stderr."""

    lowered = command.lower()
    for pattern in _DANGEROUS_PATTERNS:
        if pattern in lowered:
            raise ValueError("Command rejected because it matches a dangerous pattern")

    cwd = Path(working_directory).resolve() if working_directory else Path.cwd()
    if not cwd.exists() or not cwd.is_dir():
        raise ValueError(f"Working directory does not exist: {cwd}")

    stdout, stderr, code = await _run_shell(command, cwd, timeout_seconds)

    output_segments: list[str] = [f"Exit code: {code}"]
    if stdout:
        output_segments.append(f"STDOUT:\n{stdout.strip()}" if stdout.strip() else "STDOUT: <empty>")
    if stderr:
        output_segments.append(f"STDERR:\n{stderr.strip()}" if stderr.strip() else "STDERR: <empty>")

    return "\n\n".join(output_segments)


__all__ = ["execute_command"]
