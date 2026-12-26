"""Adjust the context index in session-plan.md (below
``<!-- gathered -->``), logging every change in the same step:
``gameright slice adjust``.

The demo's ``slice.py adjust`` (``plan_adjust.py``), carried
into GameRight (issue #1334) with its discipline intact — this
command is the index's only writer, and ``approach`` is the
Approach head's only sanctioned writer — and with one addition
the house's own test of the improvised substitute directed
(GR #1347, Function 1): where the slice's work decides
something (the card's identity carries ``decides: yes``, the
seed's default), an Approach must carry its **weighing** — the
far-side costs priced, the presumptions named, what would
change the choice — and an approach op without one is refused,
the way the demo refused an empty or over-length Approach. A
slice that decides nothing says so at seed time
(``--no-decides`` on plan/start/open); the opt-out stands in
the identity, in every packet, never as a silent default.

Ops:

    gameright slice adjust add-func PATH NAME [--cand --when TEXT] [--why TEXT] [--reason R]
    gameright slice adjust add-file PATH [--lines A-B] | add-doc PATH[#Heading] | add-doc PATH --lines A-B | add-names PATH
    gameright slice adjust rem ID|REF   (aliases rem-func PATH NAME, rem-file PATH, rem-doc REF)
    gameright slice adjust promote ID [--why TEXT] | demote ID TEXT | set-condition ID TEXT
    gameright slice adjust batch FILE|- | batch --batch-op "OP ARGS" [--batch-op ...]
    gameright slice adjust approach --text "the edit, in order" [--weighing "costs; presumptions; what would change it"] [--reason R]
    gameright slice adjust report --text "judgment" [--halt REASON]

New items are core unless --cand (a candidate needs --when).
Every op appends one line to ``_logs/gather/delta.jsonl`` (by =
$GAMERIGHT_ROLE or build; reason optional, default "(none)");
``gameright slice plan --refresh`` replays them after a re-seed.
``report`` writes ``_logs/gather/report.md`` and with --halt
also ``_logs/gather/halt``, which makes ``gameright slice open``
refuse to launch. Format: ``gameright.core.sliceindex``.
Output: applied ops fold after 12 under the handler's summary;
errors always print in full, also under --dry-run.
"""
from __future__ import annotations
from .load import (
    approach_parts,  # noqa: F401
    load,  # noqa: F401
    log,  # noqa: F401
    replay,  # noqa: F401
    run_ops,  # noqa: F401
    set_approach,  # noqa: F401
)
from .plan import (
    APPROACH_CAP,  # noqa: F401
    EPILOG,  # noqa: F401
    GATHER,  # noqa: F401
    OPS,  # noqa: F401
    PLAN,  # noqa: F401
    USAGE,  # noqa: F401
    WEIGHING_CAP,  # noqa: F401
    apply,  # noqa: F401
    clear_delta,  # noqa: F401
    delta_path,  # noqa: F401
    gather_dir,  # noqa: F401
    pack_cli,  # noqa: F401
    pack_op,  # noqa: F401
)
from .report import (
    adjust,  # noqa: F401
    build_adjust,  # noqa: F401
    report,  # noqa: F401
)
