"""prove cases / prove coverage — the reads over a tree's
prove cases (issue #545, slices S1–S4).

``prove cases`` is the routing table as a view: every case
in the universe with its trigger, its judge and its areas —
declared cases in declaration order, derived cases (slice
S4, ``casederive``) after them, marked DERIVED on the face
(that order is run order). ``prove coverage`` counts the
universe against the tree: per code-map area, the live and
skipped cases standing for it; the uncovered areas; the
unrouted cases; the judge kinds in use; the unproved cases,
counted from the runner's verdict ledger (``caseledger``): a
live case is proved only while a PASS verdict stands in the
ledger over its current fingerprint, so a case that never
ran, whose inputs moved since its last verdict (stale, named
as such), or whose standing verdict is a failure counts as
unproved, with the reason on the read's face — a standing
failure naming the failure classes its verdict carried, as
recorded on its ledger row; and — since
S3 — the shot states: the states the tree declares in its
shot-state sources, counted reached when a proved shot
case's flow stands for them, skipped when a reason is
recorded (the states file's ignore entry, or the covering
case's own skip), and unreached otherwise, named with the
file that declares them.

Neither read runs a case. All four of the design's coverage
zeros are counted here; the shot-state count reads through
the Godot shot toolset's adapter, reached lazily — a tree
whose shot states cannot be read for want of that toolset
gets an unverified verdict for that zero, never a zero it
did not measure.
"""
from __future__ import annotations
from .cases import cases_listing  # noqa: F401
from .coverage import prove_coverage  # noqa: F401
