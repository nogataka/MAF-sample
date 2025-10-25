"""Tool registry for the coding agent."""

from .command import execute_command
from .file import list_files, read_file, search_files, write_file
from .todo import manage_todos

DEFAULT_TOOLS = [
    list_files,
    read_file,
    write_file,
    search_files,
    execute_command,
    manage_todos,
]

__all__ = [
    "DEFAULT_TOOLS",
    "execute_command",
    "list_files",
    "manage_todos",
    "read_file",
    "search_files",
    "write_file",
]
