"""Core's own command definitions: ``doc changelog`` and ``prove deps``.

The registry is federated (see ``registry.load_registry``): toolsets
register through the ``gameright.commands`` entry point, but these two
commands are core's own — their handlers live in this package
(``changelog`` and ``deps``), they are the load-bearing mechanics every
consumer repo needs, and they must work with nothing but gameright-core
installed. Core registers them itself, before any discovered provider.
"""
from __future__ import annotations

from .registry import Arg, Command, Registry


def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="changelog",
            group="doc",
            help="Changelog mechanics: check entries, derive the next version, assemble a release.",
            handler="gameright.core.changelog:changelog",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: check a change set, derive the next version, or assemble a release.",
                    choices=("check", "next", "assemble"),
                ),
                Arg(
                    "root",
                    help="Repo tree to work on (default: this package's checkout).",
                ),
                Arg(
                    "diff",
                    help="File holding `git diff --name-status` output for the change set (check only).",
                ),
                Arg(
                    "range",
                    help="Git range to diff for the change set, e.g. origin/main...HEAD (check only).",
                ),
                Arg(
                    "base-ref",
                    help="Git ref the change set is measured against; base entries and changelog are read from it (check only).",
                ),
                Arg(
                    "date",
                    help="Release date for the assembled heading, YYYY-MM-DD (assemble only; default: today).",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Preview the assembled release without writing anything (assemble only).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="deps",
            group="prove",
            help="Check this machine against deps.toml: every external dep the tools need, found or missing.",
            handler="gameright.core.deps:deps",
            args=(),
        )
    )
