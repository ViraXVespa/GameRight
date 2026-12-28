from __future__ import annotations
from dataclasses import dataclass


#: The wake routing's declaration (GR #2207's
#: ledger, entry 12; built by GR #2468): each
#: wake kind's consumer derivation stands as a
#: branch of the standing_wake_entries view's
#: CASE, and the branch is declared here, once,
#: in its own module — its place in the CASE's
#: standing order and its SQL whole. The view
#: composes the CASE from the declarations at
#: view-build, so a routing landing declares
#: its branch in its own module and touches no
#: composition; the derivation's judgments stand
#: in the branches' own texts, where the
#: routing's record (GR #2184, GR #2201,
#: GR #2267) put them.
@dataclass(frozen=True)
class WakeRoute:
    """One routing branch's declaration: its
    place in the CASE's standing order — the
    order is load-bearing where branches of one
    kind stand in a sequence (a stopped wake's
    flag form before its relay form before its
    general form) — and the branch's SQL: its
    WHEN…THEN text whole, dedented from the
    CASE's column, composed back under it at
    view-build."""

    order: int
    sql: str
