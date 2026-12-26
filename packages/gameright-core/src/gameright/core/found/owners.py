from __future__ import annotations
import re
from pathlib import Path
from .routesdata import _routes_data


# --------------------------------------------------------------------------
# task owners — the project's declared task-file owners
# --------------------------------------------------------------------------

# An owner name is a lowercase kebab name — the task id shape. The
# shape is all the tool itself ever demands of an owner (issue #163);
# which names a project uses is the project's own business.
OWNER_NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")


def task_owners(root: Path) -> tuple[list[str] | None, str]:
    """(owners, problem) for a tree's declared task owners.

    A project declares who its task files may name with a top-level
    ``task_owners`` list in design/routes.yaml — the file that
    already declares the tree's layout to the tools (its doors, its
    code roots). doc task reads the declaration through here: when a
    tree declares owners, ``new`` refuses any other name and
    ``check`` flags any task file naming one. The declaration also
    orders doc task's generated index — declared owners list in
    declaration order, any other owner after them alphabetically
    (issue #203). Undeclared — no
    routes file, or no task_owners key in it — owners is None and
    any well-shaped owner name is accepted: the vocabulary is the
    project's to choose, never the tool's (the closed build/web/bot
    set this replaces was the origin project's own org chart,
    issue #163).

    A routes.yaml that is present but unreadable, or a task_owners
    value that is not a list of owner names, comes back as a problem
    in plain words: the declaration is the one input those verdicts
    stand on, so a broken one is reported by the verdict consumers,
    never silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return None, problem
    if not isinstance(data, dict) or "task_owners" not in data:
        return None, ""
    raw = data["task_owners"]
    if not isinstance(raw, list) or not raw:
        return None, (
            "design/routes.yaml task_owners must be a list of one or more "
            "owner names, e.g. task_owners: [library, docs]"
        )
    owners: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not OWNER_NAME_RE.match(entry.strip()):
            return None, (
                "design/routes.yaml task_owners entries must be lowercase "
                f"kebab owner names, got {entry!r}"
            )
        name = entry.strip()
        if name not in owners:
            owners.append(name)
    return owners, ""
