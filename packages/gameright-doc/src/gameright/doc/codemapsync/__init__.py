"""``gameright doc code-map sync``: the code map's landing
regeneration (issue #734).

The map's rows are authored — a system's name and its job are
decisions — but its tick coverage is derived content: which
files exist and which row's folder they live in is a pure
function of the tree, and derived content carries no decisions,
so it pays no adjudication (issue #731). Until this build, a
structure-moving PR hand-carried the map and two such PRs in
flight conflicted over the one shared file. Now upkeep is
machine-carried:

- a MISSING tick (a listed file that no longer exists) is
  removed from its row;
- an UNMAPPED file (a live file no row covers) joins the one
  row that lists files in its folder, placed by codemap's own
  ``add_path`` rules — the folder's owner row is a derivation,
  not a choice;
- what only a decision can settle is left standing, named:
  a DUPLICATE (which row owns a file is authored intent), a
  file whose folder no row claims or two rows claim, a file
  whose name another row already lists under a different path
  (exact coverage is the check's law, issue #147, so the loose
  name-match never silently places it).

The sync verifies its own reconciliation before it reports:
the rewritten map is re-parsed and re-diffed, and a derivable
finding left behind is the sync's defect, reported as a FAIL.
It is idempotent: a second sync over a reconciled tree changes
nothing. Its derivation is source-pure (GR #2027): it reads
the authored row set, never the standing file's line
multiplicity — a textual merge that keeps both copies of one
row (DD #2882's doubling) leaves one row standing twice, and
the sync collapses the copy before it plans, so the doubling
is cured by the derivation instead of preserved as a
duplicate decision. The collapse is the union form
(GR #2052): copies that diverge — one missing a tick the
other carries — collapse to the union of their live cells,
in first-standing tick order, in the first copy's line, so
the healed row carries every tick either copy named. Only
a duplicate across distinct systems stands as a decision.
The landing machinery runs it — the merge act
(`gameright setup merge-render`, cisetup's RENDER_COMMANDS
carries the render command) on the merged tree, and the
watcher's reconcile act when a merge conflicts on the map —
and ``doc code-map check`` names its derivable findings as
this sync's input instead of taxing a PR for them. The authored
remainder (a new system's row, a duplicate's owner) is the
author-code-map-row skill's province, not this module's —
and since issue #1007 the check fails that remainder at PR
time: an unmapped script in a folder no row claims is named
there as a failure, before it can land, because this sync can
never derive its place.
"""
from __future__ import annotations
from .build import build_sync  # noqa: F401
