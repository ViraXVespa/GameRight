from __future__ import annotations

from gameright.core.found import Found
import re
from pathlib import Path
from .. import docio
from gameright.core.doclayout import tree_path


TASKS_REL = "design/tasks"


README = "README.md"


BEGIN, END = "<!-- tasks:begin -->", "<!-- tasks:end -->"


STATUSES = ("open", "active", "blocked")


KEYS = (
    "id", "title", "owner", "status", "done-when", "resume", "needs",
    "area", "door", "job", "units", "done", "from",
)


ID_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")


FILL = "<fill"


ACTIONS = ("list", "show", "new", "update", "done", "compact", "index", "check")


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def split_needs(raw: str) -> list[str]:
    return [p.strip() for p in (raw or "").split(",") if p.strip() and p.strip() != "none"]


def parse_head(text: str) -> dict[str, str]:
    """Header fields of a task file; `title` falls back to the `# ` heading."""
    out: dict[str, str] = {}
    for line in text.split("\n"):
        if line.startswith("## "):
            break
        if line.startswith("# ") and "heading" not in out:
            out["heading"] = line[2:].strip()
            continue
        m = re.match(r"([a-z-]+):\s*(.*)$", line)
        if m and m.group(1) in KEYS and m.group(1) not in out:
            out[m.group(1)] = m.group(2).strip()
    out.setdefault("title", out.get("heading", ""))
    return out


def task_files(root: Path) -> list[Path]:
    folder = tree_path(root, TASKS_REL)
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.md") if p.name != README)


def load_tasks(root: Path) -> dict[str, dict[str, str]]:
    tasks: dict[str, dict[str, str]] = {}
    for path in task_files(root):
        try:
            head = parse_head(docio.read_text(path).text)
        except (OSError, UnicodeDecodeError):
            head = {}
        tasks[path.stem] = {**head, "path": f"{TASKS_REL}/{path.name}"}
    return tasks


def _no_folder(root: Path, tail: str, **fields: object) -> Found:
    """The not-adopted result (issue #160): a tree with no
    design/tasks/ has not taken up the tasks surface, so the
    read-side actions and check say so in plain words at INFO —
    the sibling surfaces' posture — instead of failing. `tail`
    finishes the second line for the calling action."""
    return Found(
        lines=[
            f"No {TASKS_REL}/ folder under {root}.",
            "Task files live in a tree's design/tasks/ folder; "
            f"this tree has none, so {tail}.",
        ],
        fields=fields,
    )
