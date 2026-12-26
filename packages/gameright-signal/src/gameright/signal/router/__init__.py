"""The router (plan §3.7): the brain of the signaling layer.

The router consumes the journal and turns movement into signals.
It dedupes (the same source event seen by both intake paths fires
once), orders (a merge that arrives before its PR-open still
resolves correctly, because every signal is **live-resolved**
against the source before it is acted on — a signal whose live
state has already superseded it is not emitted), runs the timers
(stall deadlines from claim declarations, green-PR ageing, flag
ageing, question deadlines, adapter watermarks), and prepares the
standing-order actuators' packets.

**Notify-only (§13 item 2, at its default):** the actuators here
prepare the exact dispatch packet and signal main with it. Nothing
in this module fires a dispatch, submits a queue job, or merges a
PR. Direct firing unlocks per-actuator only on test evidence, in a
later beat, by the Author's pace.

Every signal carries its provenance and time (§4.5): what happened,
the source it was resolved against, and when — state is never
asserted without its as-of.
"""
from __future__ import annotations
from .router import Router  # noqa: F401
from .vocabulary import (
    CATALOGUE,  # noqa: F401
    CRITICAL_KINDS,  # noqa: F401
    DEFAULT_FLAG_RECEIVER,  # noqa: F401
    DispatchVerdict,  # noqa: F401
    FLAG_AGEING,  # noqa: F401
    GPU_UNSUBMITTED_STALL,  # noqa: F401
    GREEN_PR_STALL,  # noqa: F401
    ListSink,  # noqa: F401
    ORCHESTRATOR,  # noqa: F401
    PRINCIPAL,  # noqa: F401
    Signal,  # noqa: F401
    WATERMARK_STALE,  # noqa: F401
    route_query,  # noqa: F401
)
