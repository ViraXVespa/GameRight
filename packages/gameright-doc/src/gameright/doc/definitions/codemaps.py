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


def register_code_map(registry: Registry) -> None:
    registry.register(
        Command(
            name="code-map",
            group="doc",
            help="The code map's rows (design/code-map-rows.md): check coverage, print a row, patch a row, sync the map with the tree, sweep a system.",
            handler="gameright.doc.codemap:code_map",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: diff live scripts against the map (check; a stale map is named as the landing sync's input, not a failure — a duplicate still fails, and so does a file in a folder two rows claim, with the rows named), print one row (row), patch one row (patch), reconcile the map's ticks with the live tree mechanically (sync; the landing regeneration — a missing tick is removed, an unmapped file joins its folder's owner row, duplicates and ownerless files stand named for a decision), or print a coverage checklist (sweep).",
                    choices=("check", "row", "patch", "sync", "sweep"),
                ),
                root_arg,
                Arg("path", help="Row only: a script path or a system name to print the row for."),
                Arg("system", help="Patch/sweep: the system row name (exact, else unique prefix or substring)."),
                Arg("add", help="Patch: comma-separated live paths to add to the row (the demo's repeatable --add, respelled)."),
                Arg("remove", help="Patch: comma-separated listed paths to remove from the row."),
                Arg("rename", help="Patch: comma-separated old=new path renames within the row."),
                Arg("dry-run", kind="flag", help="Patch/sync: print what would change; write nothing."),
                Arg("retire", kind="flag", help="Patch only: retire the named system's row whole, with no path operations — where the design database stands, a superseding row carrying the terminal standing (never a delete), the render following in the same act; in the file form, the system's fragment leaves the tree."),
                Arg("all", kind="flag", help="Check only: serve the whole standing body — every UNMAPPED and MISSING line — instead of the default drift form: the verdict, the drift set as counts, and the failure lines (duplicates, ambiguous and folder-unclaimed findings) in full, with the derivable drift's lines behind this flag (issue #2720)."),
            ),
            access=lambda a: value(a, "action") in ("patch", "sweep", "sync")
    and not flag(a, "dry_run"),
            posture=read_form(DRY, ACTION_DRY_FORM, specimens=({"action": "sync"}, {"action": "check"})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_code_map
