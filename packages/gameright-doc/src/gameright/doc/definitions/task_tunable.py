"""The doc group's command definitions (the changelog command is core's own).

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry, ACTION_DRY_FORM, DRY, flag, read_form, value

from .. import roadmap_labels

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)


def register_task_tunable(registry: Registry) -> None:
    registry.register(
        Command(
            name="task",
            group="doc",
            help="Shared task files in design/tasks/: list, show, new, update, done, compact, index, check.",
            handler="gameright.doc.tasks:task",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do with the tree's task files.",
                    choices=("list", "show", "new", "update", "done", "compact", "index", "check"),
                ),
                root_arg,
                Arg("id", help="Task id (file name without .md): show/new/update/done/compact."),
                Arg("owner", help="Task owner (new), or the owner to list (list). Any lowercase kebab name; a tree can declare its owners as task_owners in design/routes.yaml."),
                Arg("title", help="One-line title (new)."),
                Arg("status", help="New status (update).", choices=("open", "active", "blocked")),
                Arg("needs", help="Comma-separated task ids this waits on (new/update; 'none' clears)."),
                Arg("done-when", help="The check that proves the task is finished (new)."),
                Arg("resume", help="How a fresh session picks the task up (new)."),
                Arg("section", help="Section title to replace, e.g. 'Open questions' (update; added when missing)."),
                Arg("body", help="Body markdown (new), or the section's new body (update with --section)."),
                Arg("body-file", help="File holding the body markdown (new/update)."),
                Arg("changelog", help="With done: a markdown file to append the '- Finished task ...' bullet to."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing (new/update/done/index)."),
            ),
            access=lambda a: value(a, "action") in ("new", "update", "done", "index")
    and not flag(a, "dry_run"),
            posture=read_form(DRY, ACTION_DRY_FORM, specimens=({"action": "new"}, {"action": "list"})),
        )
    )

    registry.register(
        Command(
            name="tunable",
            group="doc",
            help="The numbers layer in design/tunables*.md: get, set, add, list, diff, range single rows.",
            handler="gameright.doc.tunables:tunable",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do with the tunables rows.",
                    choices=("get", "set", "add", "list", "diff", "range"),
                ),
                root_arg,
                Arg("key", help="Tunable key or alias (get/set/add), or a key fragment to filter by (list)."),
                Arg("set", help="The new Live cell text (set), or the new row's Live cell (add)."),
                Arg("after", help="Existing key: the new row goes below its row (add)."),
                Arg("system", help="Read only this system's file (default: every design/tunables*.md file). The vocabulary is the tree's own files: design/tunables.md is 'main', design/tunables-<name>.md is '<name>'."),
                Arg("verbose", kind="flag", help="With get: every matching row with all its fields."),
                Arg("min", help="Range minimum (range)."),
                Arg("max", help="Range maximum (range)."),
                Arg("step", help="Range step, optional (range)."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing (set/add/range)."),
            ),
            access=lambda a: value(a, "action") in ("set", "add")
    and not flag(a, "dry_run"),
            posture=read_form(DRY, ACTION_DRY_FORM, specimens=({"action": "set"}, {"action": "get"})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_task_tunable
