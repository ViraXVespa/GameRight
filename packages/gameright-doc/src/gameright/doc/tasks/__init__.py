"""``gameright doc task``: shared task files in a tree's ``design/tasks/``.

The demo's ``docs.py task`` is how Web, Build, and Bot sessions hand
work to each other across sittings: one open task is one
``design/tasks/<id>.md`` whose header (the lines before the first
``## ``) holds ``key: value`` fields — id, owner, status, done-when,
resume, needs — and whose folder README carries a generated index
between ``<!-- tasks:begin -->`` / ``<!-- tasks:end -->`` markers.
This is that lifecycle rebuilt on the registry:

    list     the open tasks (the README index lines), optionally by owner
    show     one task's header fields and where its file lives
    new      write a task file and refresh the index
    update   change status / needs, or replace one ``## `` section
    done     delete the file, unblock its dependants, refresh the index
    compact  collapse done units and drop their tried/failed/baseline lines
    index    regenerate the README index block
    check    lint the task files (the demo's load-graph ran the same)

The surface is à la carte (issue #160): a tree with no
``design/tasks/`` has not adopted it, so the read-side actions
(list, show, index) and ``check`` degrade to a plain-words INFO
there — the posture of the sibling surfaces (doc prune with no
``_logs/``, doc roadmap with no roadmap). FAIL is reserved for a
folder that exists but breaks the format, and for the write
actions (update, done) naming a task that is not there.

The invariants are the demo's: ids are lowercase kebab and equal the
file name; status is open/active/blocked;
done-when must be filled (no ``<fill`` placeholders); needs names open
tasks only; a blocked task must name what it waits on; finishing a
task deletes it (there is no archive) and a dependant left with no
needs becomes open again.

One demo invariant does not survive the move either: its closed
owner vocabulary (build/web/bot — that project's own worker roles,
issue #163). An owner here is any lowercase kebab name, the
project's own to choose; a tree that wants the names held can
declare them as ``task_owners`` in design/routes.yaml, and then
``new`` refuses any other name and ``check`` flags any task file
naming one (the declaration is read through
``gameright.core.found.task_owners``, the code_roots pattern).
The declaration orders the generated index too (issue #203):
declared owners list in declaration order, any other owner after
them alphabetically, and a tree that declares nothing gets a
plain alphabetical index — the demo's built-in build/web/bot
priority does not survive the move; a tree that wants that order
declares those names in that order and keeps it.

Two demo behaviors are deliberately not carried over. The demo's
``done`` wrote its line into the game repo's legacy
``design/changelog/X.Y.Z.md`` bullet file; here that is an explicit
opt-in — ``done --changelog <file>`` appends the same
``- Finished task <id>: <title>.`` bullet to any markdown file named —
because this repo's changelog mechanics are entry files
(`gameright doc changelog`), and a game repo chooses its own record. And the
demo's resume/command lint (which validated a Build task's launch line
against that repo's routes.yaml and tool table) is game-repo wiring,
not task format; ``check`` here validates the format only.
``task compact`` (the demo's slice-compaction pass) lives in
``taskcompact.py``.
"""
from __future__ import annotations
from gameright.core.doclayout import tree_path
from .dispatch import (
    build_task,  # noqa: F401
)
from .edits import (
    ensure_head,  # noqa: F401
    set_head,  # noqa: F401
    set_section,  # noqa: F401
    skeleton,  # noqa: F401
)
from .handler import task  # noqa: F401
from .index import (
    index_lines,  # noqa: F401
    task_problems,  # noqa: F401
    write_index,  # noqa: F401
)
from .model import (
    _no_folder,  # noqa: F401
    ACTIONS,  # noqa: F401
    BEGIN,  # noqa: F401
    END,  # noqa: F401
    FILL,  # noqa: F401
    ID_RE,  # noqa: F401
    KEYS,  # noqa: F401
    README,  # noqa: F401
    STATUSES,  # noqa: F401
    TASKS_REL,  # noqa: F401
    load_tasks,  # noqa: F401
    parse_head,  # noqa: F401
    split_needs,  # noqa: F401
    task_files,  # noqa: F401
)
from .owners import _require_task  # noqa: F401
