"""Standing rows for the page (GR #1656, #1658, #1663).

The events table stays the movements log. The page does not
fold that log on a read. An append projects the rows the
page paints — the worker, the desk, the item, the latest
firing, the census, the GPU channel — and ``/state`` reads
those rows. The GPU channel's rows live in ``gpustanding``
and call the fold's derivation. A trigger's row is its
latest *failed* firing (GR #1728, the receipts rule): a
successful firing's receipt projects no row and stands in
the log as history.

The census is a single row, bumped by a trigger on insert,
so ``/health`` and ``/feed`` report the event total without
``SELECT COUNT(*) FROM events``. A journal opened over rows
the trigger never saw seeds that one row once, at open.

The rows themselves prime the same way (GR #1690). A
journal whose standing rows were never derived from its
log — the deployment this build first shipped to, whose
rows began empty over a full log at the switch; any fresh
deployment; any loss of the derived tables — paints an
empty house until new movements accumulate, and a worker
whose next movement is its finish never appears at all.
The open that finds the log standing with no prime record
derives the rows from the log once, in the append path's
own projected form, and writes the record; an open over a
primed journal performs no replay. The prime is the one
derivation's own past tense: the journal is the only
source, and the rows are its projection, at append or at
prime, never a second fold's.

The claim rows stand among them (GR #1729, claiming/):
a worker's start on an issue effects its claim in the
append's transaction, and its closing movements release
it — claiming as a derivation of the journal, where the
typed claims ledger used to stand beside it.

The worktree rows stand among them the same way
(GR #1731, worktreepool/): the pool's assignment
acts append their movements, and the projection
derives each tree's standing — free, or held by the
worker its assignment named, under its lease — so the
pool's state is read from rows, never from git's
registry live.
"""
from __future__ import annotations
from .ensure import ensure  # noqa: F401
from .figures import (
    counts_at,  # noqa: F401
    series,  # noqa: F401
)
from .prime import (
    needs_prime,  # noqa: F401
    prime,  # noqa: F401
    primed,  # noqa: F401
)
from .projection import project  # noqa: F401
from .reads import (
    read_claims,  # noqa: F401
    read_worktrees,  # noqa: F401
)
from .record import read_record  # noqa: F401
from .schema import census_total  # noqa: F401
from .vocabulary import (
    PRIME_CHUNK,  # noqa: F401
    SERIES_MAX_POINTS,  # noqa: F401
    WORKER_SILENCE_SECONDS,  # noqa: F401
    _DB,  # noqa: F401
)
