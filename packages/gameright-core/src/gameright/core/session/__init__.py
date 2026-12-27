"""``gameright look summary``: a job's last run, in brief.

This module carries ``summary`` (the sanctioned brief read of a job's
run log — the demo's BOT.md mandates ``session module summary`` as the
only sanctioned way to read run logs) plus the run-log layout parsing
(index rows, stamps, the legacy fallback) that this read shares with
its write-side counterpart, ``gameright doc prune`` (``gameright.doc.prune`` —
the demo's ``clean`` reborn as automatic log pruning, housed in the
doc group because it deletes). The rest of session module is NOT ported:
dump/share are
superseded Grok-session archaeology, and py and scratch-server are
dropped. The demo summary's slice/query modes (``--match``,
``--section``, ``--jsonl``, ``--files``) are not ported either — the
brief read is the command; the full log stays on disk and is only
ever read in slices, never dumped.

session module's sibling slice.py — the demo's Build session
machinery (open / start / plan / adjust / expand / gather-pick /
commit over session-plan.md) — stood unported under the
disposition recorded here with the session machinery's own
(issue #550): the gathered-index core superseded by the GUIP
flow's Gather step (``gameright flow gather``, issue #552),
plan's seed, adjust's maintained index and expand's rendered
packet replaced by per-run assembly (an artefact of the tree,
not of a session: the maintained-index model superseded
deliberately, not dropped silently), the agent arm
gather-pick's model-refined gather grown into a step, and the
plan's kept sections living on as the flow's records. That
disposition was tested against the artefacts it claimed to
describe (issue #1347) and did not survive its own specimens:
the functions were distributed, the form that forced them was
not. The Author's later word (issue #1334) commissioned the
carry, and the slice machinery now stands in this package as
the worker protocol — ``gameright slice open / start / plan /
adjust / expand`` over session-plan.md, in
``gameright.core.sliceindex`` / ``sliceplan`` / ``sliceadjust``
/ ``sliceexpand`` / ``sliceopen``, generalized on the carried
map: the seed keyed on design/routes.yaml + the code map's rows
rather than the demo's own tree, the flow's records bound in
as the kept heads' content source, and the Approach carrying
its weighing behind the card's refusal. The lifecycle that
stays project-layer is the demo's programme around the core —
the week-branch model and its push ritual (commit),
references (Build-task visual-reference grants), and the
User-run launcher's folder trust — staying with the game
repos as the week system does (``gameright.godot.ship``).

This module lives in gameright-core (reorganization step 4.0): the
run-log surface is shared by ``gameright look summary`` (the read
side) and ``gameright doc prune`` (the write side, ``gameright.doc.prune``),
and core is the one home both sides may import without a sideways
toolset-to-toolset dependency.

Run logs keep the demo's layout (its run_log_lib contract), read from
``<root>/_logs/``:

    _logs/<job>/index.txt               newest first: stamp, status,
                                        summary file, note (tab-split)
    _logs/<job>/<stamp>-<job>.txt       one run's summary; its last
                                        RESULT line is the verdict
    _logs/<job>/summary.txt             legacy single-file fallback

The summary is an extraction, not a copy: job, when, the run index,
the verdict (the log's final RESULT line), the RESULT tally, the
failure lines, and the tail — fitted under a hard byte cap (the
audit's redesign target for job summaries is ≤8 KB on stdout; prove
summaries in the demo reached 240 KB). The builder is pure (tree in,
lines out) like the other look builders; the handler is a thin
registry adapter. Missing jobs, missing logs, and a missing root all
degrade to plain-words INFO with exit 0.
"""
from __future__ import annotations
from .index import (
    INDEX_NAME,  # noqa: F401
    INDEX_ROWS_SHOWN,  # noqa: F401
    LEGACY_NAME,  # noqa: F401
    MAX_FAILURE_LINES,  # noqa: F401
    MAX_SUMMARY_BYTES,  # noqa: F401
    TAIL_LINES,  # noqa: F401
    _index_rows,  # noqa: F401
    _stamp_when,  # noqa: F401
    known_jobs,  # noqa: F401
    parse_index,  # noqa: F401
)
from .summary import (
    _fit,  # noqa: F401
    build_summary,  # noqa: F401
    summary,  # noqa: F401
)
