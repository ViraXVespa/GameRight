from __future__ import annotations
from dataclasses import dataclass, field
# VIRTUAL is graph's definition, imported not copied (issue #316): the
# name-count sweep and the reference graph must agree on which funcs are
# engine-called entry points, or the sweep flags live hooks as dead.
from ..graph import GraphConfig, VIRTUAL


@dataclass(frozen=True)
class UnusedConfig:
    """Layout conventions for the unused checker; defaults are the demo's."""

    graph: GraphConfig = field(default_factory=GraphConfig)
    # Tunable registry files: read by docs/tooling, so an unreferenced
    # const there is a knob, not dead code (the demo's KEEP_DECLS).
    keep_decls: frozenset = frozenset({"scripts/data/tunables.gd"})
    # Balance data: unused vars there are not auto-promoted (the demo's rule).
    balance_prefix: str = "scripts/data/balance/"


DEFAULT_CONFIG = UnusedConfig()
