"""File manipulation tools for the coding agent."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

from agent_framework import ai_function

_MAX_FILE_CHARS = 200_000


def _resolve_path(path: str | os.PathLike[str]) -> Path:
    return (Path.cwd() / Path(path)).resolve() if not Path(path).is_absolute() else Path(path).resolve()


@ai_function(
    name="list_files",
    description="List files and directories in a target path.",
)
def list_files(
    directory: Annotated[str, "Directory to inspect"],
    recursive: Annotated[bool, "Recursively traverse sub-directories"] = False,
) -> str:
    """Return a formatted listing of files and folders."""

    base = _resolve_path(directory)

    if not base.exists() or not base.is_dir():
        raise ValueError(f"Directory does not exist: {base}")

    entries: list[str] = []

    if recursive:
        for root, dirs, files in os.walk(base):
            rel_root = Path(root).relative_to(base)
            prefix = str(rel_root) if rel_root != Path('.') else '.'
            for name in sorted(dirs):
                entries.append(f"[DIR]  {Path(prefix) / name}")
            for name in sorted(files):
                entries.append(f"[FILE] {Path(prefix) / name}")
    else:
        for entry in sorted(base.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
            label = "[FILE]" if entry.is_file() else "[DIR] "
            entries.append(f"{label} {entry.name}")

    if not entries:
        return f"No entries found in {base}"

    header = f"Listing `{base}` (recursive={recursive}):"
    return header + "\n" + "\n".join(entries)


@ai_function(
    name="read_file",
    description="Read the contents of a file with a safe length cap.",
)
def read_file(
    file_path: Annotated[str, "Path to the target file"],
) -> str:
    """Read and return the content of the specified file."""

    path = _resolve_path(file_path)
    if not path.exists() or not path.is_file():
        raise ValueError(f"File does not exist: {path}")

    text = path.read_text("utf-8", errors="ignore")
    if len(text) > _MAX_FILE_CHARS:
        return text[:_MAX_FILE_CHARS] + "\n\n[Truncated output due to size limit]"
    return text


@ai_function(
    name="write_file",
    description="Write text content to a file, creating parents if necessary.",
)
def write_file(
    file_path: Annotated[str, "Path to create or overwrite"],
    content: Annotated[str, "Text content to persist"],
) -> str:
    """Write content to disk, creating parent directories if necessary."""

    path = _resolve_path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"Successfully wrote {path} (size={len(content)} characters)"


@ai_function(
    name="search_files",
    description="Search for files using glob patterns.",
)
def search_files(
    directory: Annotated[str, "Directory to search"],
    pattern: Annotated[str, "Glob pattern such as '*.py'"],
) -> str:
    """Search for files matching a glob-style pattern."""

    base = _resolve_path(directory)
    if not base.exists() or not base.is_dir():
        raise ValueError(f"Directory does not exist: {base}")

    matches = [str(path) for path in base.rglob(pattern)]
    if not matches:
        return f"No files found in {base} matching '{pattern}'"

    return "\n".join(matches)


__all__ = [
    "list_files",
    "read_file",
    "write_file",
    "search_files",
]
