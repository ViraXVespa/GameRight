## A seat's tree venv: built cold

A seat's tree venv is built from scratch, by the
ordinary path: create the venv, then
editable-install the tree's ten packages into it.
There is no template, no shared store, and no
second path — the cold build is the only build.

A warm path stood here once (issue #1480): a
template venv per (repo, interpreter, extras)
fingerprint, copied per seat with only the
editable loop run seat-side. Measured on
2026-12-21 — a controlled warm-vs-cold pair on
the house's VM, read against the seat-span
store's median 420s setup — the mechanism saved
≈2.7s per materialization, under 1% of a seat's
setup, because the step it skipped (venv creation
and the extras install) was never the expensive
step; the editable loop, which every path pays,
is. Its spans also reached no durable store, so
its cost-benefit stood unreadable until the
measurement was taken by hand. On that verdict
the Author retired the surface ("Kill it.",
2026-12-21). A future warm mechanism is proposed
only behind the same measurement, taken first:
the saved share of a real setup, with its spans
recorded durably — the condition stands on issue
#1480's face.
