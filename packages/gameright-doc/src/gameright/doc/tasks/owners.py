from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, task_owners
from gameright.core.doclayout import tree_path
from .model import FILL, ID_RE, STATUSES, TASKS_REL, _Refused, load_tasks


def _owner_ok(owner: str, declared: list[str] | None) -> bool:
    """Whether an owner name is usable in this tree.

    The shape is the tool's only standing demand — a lowercase kebab
    name, the id shape. When the tree declares its owners
    (task_owners in design/routes.yaml) the name must also be one of
    them; undeclared, any well-shaped name passes."""
    if not ID_RE.match(owner or ""):
        return False
    return declared is None or owner in declared


def _declared_owners(root: Path) -> list[str] | None:
    """The tree's declared task owners, or None when it declares none.

    A broken declaration raises _Refused with the problem in plain
    words: the actions that judge an owner against the declaration
    (new, and the shape proof behind show/update/done) stand on it,
    so none of them proceeds past a declaration it cannot read.
    `check` reports the same problem as a lint line instead (see
    task_problems)."""
    declared, problem = task_owners(root)
    if problem:
        raise _Refused(problem)
    return declared


def _index_owner_order(root: Path) -> list[str] | None:
    """The declared owners as the index's ordering, or None.

    Ordering is presentation, not judgement, so unlike
    _declared_owners it never refuses: a declaration that cannot
    be read orders nothing (task_problems reports the breakage),
    and the index falls back to plain alphabetical."""
    declared, problem = task_owners(root)
    return None if problem else declared


def _task_shape_problem(tid: str, head: dict[str, str], declared: list[str] | None) -> str:
    """Why a parsed header is not a task's own shape, or '' when it is.

    design/tasks/ holds one task per file, but any .md file can land
    there — notes, a stray doc, binary junk. load_tasks reads them
    all (check's job is to report them), so the actions that present,
    mutate, or DELETE a file must first prove the target parses as a
    task: an `id:` naming the file, a known owner and status, and a
    filled done-when — the same core shape task_problems lints."""
    problems: list[str] = []
    if head.get("id") != tid:
        if "id" in head:
            problems.append(f"its `id:` says {head['id']!r}, not the file name")
        else:
            problems.append("it has no `id:` header")
    if not _owner_ok(head.get("owner") or "", declared):
        problems.append("it has no valid `owner:` header")
    if head.get("status") not in STATUSES:
        problems.append("it has no valid `status:` header")
    if not head.get("done-when") or FILL in head.get("done-when", ""):
        problems.append("it has no filled `done-when:` header")
    return "; ".join(problems)


def _require_task(root: Path, tid: str) -> dict[str, str]:
    """The named task, proven to be one — or a plain-words refusal.

    show/update/done act on exactly one file; done deletes it. A
    target that is not a task file is refused before anything is
    read for editing, stamped, or unlinked."""
    tasks = load_tasks(root)
    if tid not in tasks:
        raise _Refused(
            f"no task {tid or '(none named)'}; open tasks: "
            f"{', '.join(tasks) or 'none'}."
        )
    try:
        docio.read_text(tree_path(root, TASKS_REL) / f"{tid}.md")
    except (OSError, UnicodeDecodeError):
        raise _Refused(
            f"task {tid} is not readable UTF-8 text; refusing to act on it."
        ) from None
    problem = _task_shape_problem(tid, tasks[tid], _declared_owners(root))
    if problem:
        raise _Refused(
            f"{TASKS_REL}/{tid}.md is not a task file ({problem}); "
            "refusing to act on it. `gameright doc task check` lists "
            "what a task file needs."
        )
    return tasks[tid]


def _read_task_file(root: Path, tid: str) -> tuple[Path, docio.TextFile]:
    path = tree_path(root, TASKS_REL) / f"{tid}.md"
    if not path.is_file():
        raise _Refused(f"no task {tid}; open tasks: {', '.join(load_tasks(root)) or 'none'}.")
    try:
        return path, docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"task {tid} is not readable UTF-8 text; refusing to edit it.") from None
