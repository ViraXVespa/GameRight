"""The state fold (GR #1260): the journal's host computes the
standing state the signal page renders, and serves the state —
not the whole journal.

The page's question (the Author, 2026-12-18 17:33 CST: "Why
do you need all of the events?") and her diagnosis (17:36 CST:
the monitor widgets were set for forever instead of the past
10 minutes or so, until expanded) named the shape: everything
the page renders is current state (the latest standing record
per subject) or a bounded aggregate (the movement figures'
hour and day, the monitors' series) — nothing renders the
event stream itself beyond the travellers a movement rides in
on. So the fold that used to run in the page over the whole
24-hour window runs here, on the host that holds the journal,
and the page's first answer is the fold's output: desks, the
open set of workers with their standing records, the GPU
tenant and staged jobs, the triggers' latest records, the
standing items, the figures, and the monitors' default series
(the last 10 minutes, 41 points at 15-second spacing).
Expansion reaches the standing 24-hour window on demand as
computed points (97 at 15-minute spacing) plus a point query
for the scrub's exact read — points and counts, never events.
Staying current costs a patch: the subjects whose standing
record changed since the reader's cursor, the removals, the
fresh figures and series, and the small transient list (the
new movements themselves, for the travellers).

This module is a faithful port of the page's fold (the
generated page in tools/showcase.py) — the same lifecycle
matching (#1222), the same GPU aliasing (#1179), the same
desk naming and shades, the same open set — run over the
served events (``served_event`` below is the one served
shape: the envelope's fields with the line derivation's
fields standing in place of the stored authored field).
The parity fixture in the test suites holds the two folds
to the same output on the same corpus, view by view, so a
divergence fails loudly instead of drifting.

The legacy whole-feed life stands in publish.py untouched:
an endpoint that does not serve this state form is read by
the page in Batch A's staged/delta form, exactly as before.
"""
from __future__ import annotations
from .desks import (
    HOUSE_DESKS,  # noqa: F401
    desk_for,  # noqa: F401
    desk_name,  # noqa: F401
    desk_style,  # noqa: F401
    item_ref,  # noqa: F401
    item_title,  # noqa: F401
)
from .fold import Fold  # noqa: F401
from .lifecycle import (
    LifecycleBook,  # noqa: F401
    gpu_channel,  # noqa: F401
    gpu_section,  # noqa: F401
    note_gpu,  # noqa: F401
)
from .records import (
    bounded_record,  # noqa: F401
    bounded_triggers,  # noqa: F401
    build_record,  # noqa: F401
    diff_records,  # noqa: F401
    journal_evidence,  # noqa: F401
    order_events,  # noqa: F401
)
from .series import (
    default_series,  # noqa: F401
    figures,  # noqa: F401
    long_series,  # noqa: F401
    point_counts,  # noqa: F401
    users_at,  # noqa: F401
)
from .vocabulary import (
    DEFAULT_SERIES_POINTS,  # noqa: F401
    DEFAULT_SERIES_SPAN_MS,  # noqa: F401
    FIG_DAY_MS,  # noqa: F401
    FIG_HOUR_MS,  # noqa: F401
    FIG_KIND_TYPES,  # noqa: F401
    LONG_SERIES_POINTS,  # noqa: F401
    LONG_SERIES_SPAN_MS,  # noqa: F401
    STALE_AGE_SECONDS,  # noqa: F401
    STATE_ENVELOPE,  # noqa: F401
    TRACKED_FIRING_OUTCOMES,  # noqa: F401
    norm_type,  # noqa: F401
    served_event,  # noqa: F401
    ts_ms,  # noqa: F401
    type_class,  # noqa: F401
)
from .workers import serialize_subjects  # noqa: F401
