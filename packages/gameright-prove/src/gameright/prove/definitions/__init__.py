"""The prove group's generic command definitions.

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core. The prove group is split across two providers:
this package carries the generic half (contracts, catalogs,
mcp-parity, load-graph, docs-size, file-cap, selftests, the prove umbrella, and the
group's ``about``), while the Godot toolset's
``gameright.godot.definitions.prove`` carries the Godot half
(script-cap, the runtime gates, dupes, unused) since step 5. The
``deps`` command is core's own definition, not this group's.

This package also registers the status group's ``bot-status``: the
Maintenance job loop's measurements are this package's own checks
(file-cap, docs-size, the prove ruleset) plus its lazy reads of the
Godot and doc toolsets, so the loop lives where its measurements
do — the status group's other command (``packet``) and its
``about`` stay core's own. It likewise registers the status
group's ``cluster-report``: the per-cluster report format the
constitution prescribes, emitted and checked from the same field
list the job table's home package carries."""

from __future__ import annotations

from gameright.core.registry import Arg, Registry, module_registrars

from gameright.core.definitions import register_about


prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register(registry: Registry) -> None:
    # The folder's modules compose by discovery (GR #2207's
    # ledger, entry 7; GR #2460): every module exposing
    # ``register`` is composed in module-name order; the
    # hand-kept import-and-call chain retired with that build.
    for module_register in module_registrars(__package__):
        module_register(registry)
    register_about(registry, "prove")
