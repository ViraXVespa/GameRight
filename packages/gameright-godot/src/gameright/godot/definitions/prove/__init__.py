"""The prove group's Godot command definitions.

The prove group is split across two providers: the generic half
(contracts, catalogs, load-graph, docs-size, selftests, the prove
umbrella, and the group's ``about``) is registered by the
``gameright-prove`` package through its own ``gameright.commands``
entry point, while this module registers the Godot half
(script-cap, the runtime gates, dupes, unused, extract, and the
gdtoolkit pair format / style) from the
Godot toolset, through this package's entry point (named ``prove-godot``
to leave ``prove`` to gameright-prove). The ``deps`` command is
core's own definition. Nothing here is imported by core."""
from __future__ import annotations
from .gates import godot_arg  # noqa: F401
from .register import register  # noqa: F401
from .script_cap import prove_root  # noqa: F401
