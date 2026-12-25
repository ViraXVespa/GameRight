"""The doc group's command definitions (the changelog command is core's own).

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry

from .. import roadmap_labels
from .prune_drift import register_prune_drift
from .patch_new import register_patch_new
from .task_tunable import register_task_tunable
from .code_map import register_code_map
from .roadmap import register_roadmap

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    register_prune_drift(registry)
    register_patch_new(registry)
    register_task_tunable(registry)
    register_code_map(registry)
    register_roadmap(registry)

    register_about(registry, "doc")
