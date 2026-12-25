"""``gameright prove re-gate``: the delta-scoped
re-gate (issue #1480).

The seat leg's third measured cost: main moves under a
seat — some forty landings in the filing's specimen
day — and each move was answered by re-running the
seat's whole gate set from the top, because nothing
recorded what the seat had last gated at and no one
command answered "what does the delta since then
need?". The re-verification a moved main actually
owes is a function of the delta: the seat's own advance
plus everything main brought in since the last gate,
judged by the same selection the umbrella runs over
any change set.

This command is that answer, kept thin on purpose:

- ``--since`` names the ref the seat last gated at.
  Without one, the command reads its own marker — a
  per-tree state file in the tree's git directory
  (``gameright-regates.json``), written only by a
  green re-gate — and a seat with neither is refused
  in plain words, naming the remedy. A marker that
  cannot be read is a refusal, never a silent reset:
  resetting would quietly widen the next re-gate to
  the whole tree, the wholesale habit this retires.
- The marker carries two points: the last-gated head
  and the main-side point it was gated against. With
  both standing, the delta since the marker separates
  into the branch's own advance, main's advance, and
  the intersection — the paths main's advance shares
  with the branch's own change, with the
  gate-sensitive shared surfaces (the changelog
  fragments under ``changelog/unreleased/`` and the
  growth ledgers, ``design/baseline-growth.json`` and
  ``design/baseline-growth.d/``) counted as
  intersecting whenever main's advance touches them.
  Base-side material is the base's own, judged at its
  landing; the delta judgment never reads it as the
  branch's change (issue #1544).
- A delta that is main-side only and disjoint — a
  merge-up that touched nothing the branch changed
  and no shared surface — needs no run at all: the
  marker's verdict carries, the marker advances to
  the new head and the new main point, and the
  re-gate answers in seconds. The byte-identical
  delta is this carry's degenerate case, not a
  separate condition. Any other delta is judged by
  the umbrella over the branch-side span — the same
  ``<main>...HEAD`` span the PR-range check reads —
  with its selection scoped to the branch's own
  advance plus the intersection, and the run says so,
  naming the counts and any shared surface hit.
- A span that cannot be separated — a marker with no
  main point (one written before this form), a main
  point the current main does not descend from, a
  main not yet merged into HEAD — falls back to the
  union range ``<since>...HEAD`` for that run, named
  as the fallback it is; a green verdict writes the
  main point the next run separates against.
- The verdict is the umbrella's own: ``prove_diff``
  over the span, its selection, its always-run set
  and its full-trigger defaults standing exactly as
  they stand for any change set. No gate is weakened
  by the scoping — a scoped path that touches a
  full-trigger surface selects the whole suite, the
  safe default the selection already carries. What
  the re-gate scopes is the *question*, never the
  standard.
- On a green verdict the marker advances to HEAD.
  On red it does not move, and says so: the next
  re-gate re-asks from the same point.

MCP classification (see ``gameright.core.mcp.ACCESS``):
the umbrella's own — a run executes the selected
checks and records their verdicts in the tree's
ledger, as ``prove prove`` does.
"""
from __future__ import annotations
from .gate import re_gate  # noqa: F401
from .marker import (
    MARKER_NAME,  # noqa: F401
    SHARED_FILES,  # noqa: F401
    SHARED_PREFIXES,  # noqa: F401
    _is_shared,  # noqa: F401
    _marker_path,  # noqa: F401
    _read_marker,  # noqa: F401
    separate,  # noqa: F401
)
