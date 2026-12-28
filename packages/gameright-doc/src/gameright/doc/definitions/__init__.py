"""The doc group's command definitions (the changelog command is core's own).

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry, module_registrars

from .. import roadmap_labels

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    # The folder's modules compose by discovery (GR #2207's
    # ledger, entry 7; GR #2460): every module exposing
    # ``register`` is composed in module-name order; the
    # hand-kept import-and-call chain retired with that build.
    for module_register in module_registrars(__package__):
        module_register(registry)

    register_about(registry, "doc")
