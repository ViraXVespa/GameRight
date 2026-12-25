"""The extract gate: one named extraction proposal, judged against
the demo's gated flow (design/grok-bot-extract.md).

The demo's extract work was never a code-moving command; it was a
gated job. The User named a cluster and an owner route, and the
flow refused to proceed until each gate stood: the duplication was
measured (not eyeballed), the pair was not one the curated
do-not-merge list keeps separate, and an existing owner would stay
under the ship floor with the moved code inside it. GameRight
carried the detection half (the dupes sweep and its allow gate)
but none of the gates around an actual extraction; this module is
those gates, as a read-only judge. It moves nothing: a PASS is a
ruling that the named extraction may proceed, and the moving is
still the cutter's own work (the split tooling, the code map, the
prove run the constitution prescribes).

The gates, in the order judged, each with the read that judges it:

1. Proposal shape — exactly one receiving owner is named: an
   existing file (`owner`) or a module to create (`new_module`),
   inside the tree. Both, neither, a missing owner, or an
   already-existing "new" module refuse before anything is swept.
2. Measured duplication — the cluster is named by the key the
   dupes sweep gives it, and the row must clear the same
   near-identical bar the dupes gate applies (every `run` row,
   plus any kind at or over the gate score). A key naming no row,
   or a row under the bar, refuses: look-alikes that fail the
   near-identical test are how unlike flows get merged.
   A gated row the allow file confesses is not refused — it is
   reported as what it is, a resolved duplicate (status INFO,
   the confession's why quoted): the confession is one of the
   extract job's two legitimate end states, not a failure.
3. Do-not-merge — the cluster's files must not span both files
   of a pair the tree's do-not-merge list keeps separate. A hit
   refuses, quoting the row's why; only a User override of that
   specific row opens the extraction.
4. The receiving owner's floor — the moved body (measured from
   the first copy's span, in bytes) landing in the owner must
   leave the owner under the floor. An owner that already holds
   a copy of the cluster does not grow: its own copy is the one
   that stays. A new module is judged on the moved body alone.
   The floor is the demo's ship floor (10,000 bytes); the caller
   (the prove bridge) passes its own cap as `limit`.

The flow's User gate is the command's shape: nothing here sweeps
or routes until a named cluster and a named owner are handed to
it, which is the demo's "do not start this flow unless the User
named extract" carried as an interface.
"""
from __future__ import annotations
from .judge import run  # noqa: F401
from .shape import (
    SHIP_FLOOR,  # noqa: F401
    _span_bytes,  # noqa: F401
)
