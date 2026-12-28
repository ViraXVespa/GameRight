"""The doc group's command definitions (the changelog command is core's own).

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry, flag, read_form

from .. import roadmap_labels

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)


def register_prune_drift(registry: Registry) -> None:
    registry.register(
        Command(
            name="prune",
            group="doc",
            help="Prune old run logs under _logs/ to a total-size budget. Dry-run unless --apply.",
            handler="gameright.doc.prune:prune",
            args=(
                root_arg,
                Arg("max-mb", type="int", default=100, help="Total-size budget for _logs/ in MB (default 100)."),
                Arg("apply", kind="flag", help="Actually delete. Without it, prune only reports what it would delete."),
            ),
            access=lambda a: flag(a, "apply"),
            posture=read_form((("apply", False),), "the prune listing, unapplied", specimens=({"apply": True}, {})),
        )
    )

    registry.register(
        Command(
            name="drift",
            group="doc",
            help="Restated-fact drift guard: judge the facts the tree declares in design/drift.toml — a value, a set, a byte-identical copy, or relative links, each restated in more than one home — and fail naming both statements and their homes when the restatements disagree.",
            handler="gameright.doc.drift:drift",
            args=(
                root_arg,
                Arg("file", help="Declarations file, relative to the root (default: design/drift.toml)."),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_prune_drift
