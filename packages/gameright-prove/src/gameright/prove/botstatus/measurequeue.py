from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from gameright.core.found import (
    Found,
    _git,
    _missing_root,
    _root,
    _walk,
    parse_routes,
    task_owners,
)
from gameright.core.doclayout import tree_path
from .read import TASKS_REL
from .line import _optional_module


@dataclass
class QueueMeasure:
    """The tree's open task queue: its standing items, or why
    there is no queue to show."""

    state: str  # "open" | "empty" | "not-adopted" | "unmeasured"
    headline: str
    items: list[str] = field(default_factory=list)
    counts: dict = field(default_factory=dict)


def _measure_task_queue(root: Path) -> QueueMeasure:
    """The open tasks standing in the tree's design/tasks/,
    read through the doc toolset's own loader — the rows are
    the surface's, reformatted for the worklist, never
    re-parsed here (the _cap_items discipline)."""
    if not (tree_path(root, TASKS_REL)).is_dir():
        return QueueMeasure(
            "not-adopted",
            "not adopted — this tree has no design/tasks/ "
            "folder, so no work is handed over through the task "
            "queue here (`gameright doc task` is the surface; "
            "a tree adopts it by laying the folder down)",
            counts={"tasks": 0},
        )
    tasks_module = _optional_module("gameright.doc.tasks")
    load_tasks = getattr(tasks_module, "load_tasks", None)
    if load_tasks is None:
        return QueueMeasure(
            "unmeasured",
            "not measured — the task surface lives in the doc "
            "toolset (gameright-doc), which is not installed "
            "for this Python — install it to read the queue",
            counts={"tasks": 0},
        )
    split_needs = getattr(tasks_module, "split_needs", None)
    tasks = load_tasks(root)
    if not tasks:
        return QueueMeasure(
            "empty",
            "empty — no tasks standing in design/tasks/ "
            "(a finished task is deleted, so no files is no work)",
            counts={"tasks": 0},
        )
    declared, problem = task_owners(root)
    order = {name: i for i, name in enumerate(declared or ())} if not problem else {}

    def sort_key(kv: tuple[str, dict]) -> tuple[int, str, str]:
        tid, task = kv
        owner = task.get("owner", "")
        return (order.get(owner, len(order)), "" if owner in order else owner, tid)

    items: list[str] = []
    by_status: dict[str, int] = {}
    for tid, task in sorted(tasks.items(), key=sort_key):
        status = task.get("status", "")
        if status:
            by_status[status] = by_status.get(status, 0) + 1
        bits = [bit for bit in (task.get("owner", ""), status) if bit]
        line = tid + (f" ({' / '.join(bits)})" if bits else "")
        line += f": {task.get('title', '') or tid}"
        needs = split_needs(task.get("needs", "")) if split_needs else []
        if needs:
            line += f" — needs {', '.join(needs)}"
        items.append(line)
    parts = [
        f"{by_status[status]} {status}"
        for status in ("open", "active", "blocked")
        if by_status.get(status)
    ]
    parts += [
        f"{count} {status}"
        for status, count in sorted(by_status.items())
        if status not in ("open", "active", "blocked")
    ]
    headline = f"{len(items)} task(s) standing in {TASKS_REL}/"
    if parts:
        headline += f" — {', '.join(parts)}"
    return QueueMeasure(
        "open", headline, items=items, counts={"tasks": len(items), **by_status}
    )
