"""Simple JSON-backed TODO management."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Annotated, List, Optional

from agent_framework import ai_function


def _todo_file() -> Path:
    return Path.cwd() / ".coding-agent-todos.json"


@dataclass
class TodoItem:
    id: int
    task: str
    completed: bool
    created_at: str
    completed_at: Optional[str] = None


def _load_todos() -> List[TodoItem]:
    store = _todo_file()
    if not store.exists():
        return []
    try:
        data = json.loads(store.read_text("utf-8"))
    except json.JSONDecodeError:
        return []
    todos: List[TodoItem] = []
    for entry in data:
        try:
            todos.append(
                TodoItem(
                    id=int(entry.get("id")),
                    task=str(entry.get("task")),
                    completed=bool(entry.get("completed")),
                    created_at=str(entry.get("created_at")),
                    completed_at=entry.get("completed_at"),
                )
            )
        except (TypeError, ValueError):
            continue
    return todos


def _save_todos(todos: List[TodoItem]) -> None:
    store = _todo_file()
    payload = [asdict(todo) for todo in todos]
    store.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _format_summary(todos: List[TodoItem]) -> str:
    if not todos:
        return "No TODOs found"

    lines: list[str] = []
    completed = 0
    for todo in sorted(todos, key=lambda t: t.id):
        status = "✓" if todo.completed else "○"
        if todo.completed:
            completed += 1
        suffix = ""
        if todo.completed_at:
            suffix = f" (completed: {todo.completed_at})"
        lines.append(f"{status} #{todo.id}: {todo.task}{suffix}")

    lines.append("")
    lines.append(f"Total: {len(todos)}, Completed: {completed}, Pending: {len(todos) - completed}")
    return "\n".join(lines)


@ai_function(
    name="manage_todos",
    description="Manage project TODO items stored in a JSON file.",
)
def manage_todos(
    action: Annotated[str, "Operation to perform: add, list, complete, remove"],
    task: Annotated[str | None, "Task description (add)"] = None,
    todo_id: Annotated[int | None, "Target TODO id (complete/remove)"] = None,
) -> str:
    """Maintain project TODOs stored in a JSON file at the workspace root."""

    todos = _load_todos()
    normalized = action.strip().lower()

    if normalized == "list":
        return _format_summary(todos)

    if normalized == "add":
        if not task:
            raise ValueError("Task description is required when adding a TODO")
        next_id = max([todo.id for todo in todos], default=0) + 1
        todos.append(
            TodoItem(
                id=next_id,
                task=task,
                completed=False,
                created_at=datetime.utcnow().isoformat(),
            )
        )
        _save_todos(todos)
        return f"Added TODO #{next_id}: {task}"

    if normalized == "complete":
        if not todo_id:
            raise ValueError("TODO id is required when completing an item")
        for todo in todos:
            if todo.id == todo_id:
                if todo.completed:
                    return f"TODO #{todo_id} is already completed"
                todo.completed = True
                todo.completed_at = datetime.utcnow().isoformat()
                _save_todos(todos)
                return f"Completed TODO #{todo_id}: {todo.task}"
        raise ValueError(f"TODO #{todo_id} not found")

    if normalized == "remove":
        if not todo_id:
            raise ValueError("TODO id is required when removing an item")
        filtered = [todo for todo in todos if todo.id != todo_id]
        if len(filtered) == len(todos):
            raise ValueError(f"TODO #{todo_id} not found")
        _save_todos(filtered)
        return f"Removed TODO #{todo_id}"

    raise ValueError("Unknown action. Use add, list, complete, or remove.")


__all__ = ["manage_todos"]
