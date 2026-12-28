"""Core's setup command definitions, from ``setup starter`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, STAND_DOWN, flag, handler_wired
from .starter_help import (
    COMMAND_HELP,
    MODULE_HELP,
    ROUTE_HELP,
    AGENT_HELP,
    SCENARIO_HELP,
    ENGINE_HELP,
    SOURCE_CONTROL_HELP,
    READ_ONLY_HELP,
    UNDERSTAND_WEB_SEARCH_HELP,
    CHECK_HELP,
)


def register_setup_starter(registry: Registry) -> None:
    registry.register(
        Command(
            name="starter",
            group="setup",
            help=COMMAND_HELP,
            handler="gameright.core.starter:starter",
            args=(
                Arg(
                    "root",
                    help="Repo tree to lay the starter into (default: the project tree the working directory is in — or, in an empty directory with no project tree above it, the working directory itself: the starter creates its own root).",
                ),
                Arg(
                    "topic",
                    help="Slug of the first design topic; names its door file design/<topic>.md (default: first-topic).",
                ),
                Arg(
                    "surface",
                    many=True,
                    help="An actor surface to record in the AGENTS.md path table and the routes boot paths (repeatable; default: a single surface named 'default').",
                ),
                Arg(
                    "code-root",
                    many=True,
                    help="A folder holding the project's own code, declared as code_roots in design/routes.yaml (repeatable; omitted: the checkers' default roots apply and no line is written).",
                ),
                Arg(
                    "module",
                    many=True,
                    help=MODULE_HELP,
                ),
                Arg(
                    "language",
                    many=True,
                    help="A language the language module writes a law doc for, protocol/language-<name>.md (repeatable; required by --module language).",
                ),
                Arg(
                    "machine",
                    many=True,
                    help="A machine the machine module writes a protocol for, protocol/machine-<name>.md — a descriptive name, never a path (repeatable; required by --module machine).",
                ),
                Arg(
                    "tool-area",
                    many=True,
                    help="A tool area the tool-catalogues module writes a catalogue for, protocol/tools-<area>.md (repeatable; required by --module tool-catalogues).",
                ),
                Arg(
                    "route",
                    many=True,
                    help=ROUTE_HELP,
                ),
                Arg(
                    "agent",
                    many=True,
                    help=AGENT_HELP,
                ),
                Arg(
                    "scenario",
                    help=SCENARIO_HELP,
                ),
                Arg(
                    "engine",
                    help=ENGINE_HELP,
                ),
                Arg(
                    "source-control",
                    help=SOURCE_CONTROL_HELP,
                    choices=("github", "local-git", "none"),
                ),
                Arg(
                    "read-only",
                    help=READ_ONLY_HELP,
                    choices=("true", "false"),
                ),
                Arg(
                    "understand-web-search",
                    help=UNDERSTAND_WEB_SEARCH_HELP,
                    choices=("true", "false"),
                ),
                Arg(
                    "roadmap-mode",
                    help="The roadmap mode the starter's `doc roadmap init` scaffolds: milestones (default) or pillars.",
                    choices=("milestones", "pillars"),
                ),
                Arg(
                    "classify",
                    kind="flag",
                    help="Worksheet only: classify the tree's existing design/ and protocol/ docs (routes role, header status, functional class, proposed destination) and write nothing. The migration path for a tree that already has a corpus.",
                ),
                Arg(
                    "check",
                    kind="flag",
                    help=CHECK_HELP,
                ),
                Arg(
                    "force",
                    kind="flag",
                    help="Replace starter-managed files that already exist with different content (without it, a differing file is a refusal and nothing is written). Create-once files (changelog/README.md, SETUP_NOTES.md) are never replaced, with or without --force.",
                ),
            ),
            access=lambda a: not flag(a, "classify"),
            posture=handler_wired(STAND_DOWN),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_setup_starter
