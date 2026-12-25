"""The state view (GR #1260, the Author's shape): the standing
state computed at the journal, in Postgres, as a view — one
query returns everything the signal page needs, whole, as its
first call.

The Author's direction on this build's shape (2026-12-18
19:58 CST, verbatim): "Also, something seems wrong with the
SQL stuff. It comes into view in phases... Like, a few more
things load every few seconds or so on refresh. You should
have an SQL view that gets everything it needs as the first
call."

So the fold that assembles the state does not run in the
publisher over event slices. It stands here, with the
journal's Postgres backend (journal_postgres.py applies this
schema when the store opens — the deployment's standing form
for schema: CREATE ... IF NOT EXISTS / CREATE OR REPLACE,
idempotent at open, versioned with the package):

- ``signal_state`` — the view: one row, the standing state
  record at the journal's head, computed by
  ``signal_record`` in the same statement, so the record
  and the head it stands at are one snapshot. **Retired**
  (GR #1656, completed by GR #1682): the page reads
  standing rows, and the view, ``signal_record``, and its
  sibling readers stand removed from the schema — the
  DROPs at SERIES_AND_VIEW below are what a Postgres
  open now applies for them.
- ``signal_subjects(seq, since)`` — the same subjects as they
  stood at a journal sequence: the delta gather's cursor
  read, one query per cursor.
- ``signal_long_series`` / ``signal_counts_at`` — the
  monitors' expansion and the scrub's exact read.
  **Retired** with the view above: their reads are
  ``standing_series`` / ``standing_counts_at`` over the
  ``standing_samples`` table.

The derivations are statefold's, ported derivation by
derivation: the per-event facts (the item reference, the
desk, the served viewer line — the line derivation of
lines.py as a SQL function), the lifecycle matching (#1222)
and the GPU aliasing (#1179) as recursive walks carrying the
fold's state, the standing subjects as latest-per-group
reads, the series as samples over the lifecycle and item
intervals. The parity fixture (test_stateview.py) holds the
view's record and statefold's record to the same output on
the same corpus, view by view: statefold remains the
fixture's judge and the serving form for the journal's
local backends (SQLite / JSONL); on the Postgres backend —
the deployment's — the view was the serving path until
GR #1656, when the publisher began asking the journal
for the standing record on every backend, as it now does.

The viewer samples the Users series reads stand in the
journal too (``viewer_samples``): the endpoint notes its
read count there, so the view's series is the journal's own
data, not the publisher's memory.

The bounded initial record (GR #1354) stands here too:
``signal_bounded`` derives the first paint's slice from
the whole record (statefold.bounded_record's SQL form),
and ``signal_initial_cache`` holds it as a maintained
row. Its refresh (``signal_refresh_initial``, the
publisher's pump on the append cadence) is retired
with the view's composition (GR #1682); the live
initial read is statefold.bounded_record over the
standing record, inside the Author's half-second at
any journal scale, and the cache row stands unread. The counts the record
carries keep the desk workers and the job holders as
distinct sets (GR #1365): a standing that comes only
from queue jobs is a job holder's, and the header's
worker count is the desk-worker open set alone. The
record ages that set too (GR #1365): an open desk worker
whose last movement stands more than the stale age —
7200 seconds, statefold.STALE_AGE_SECONDS, the same
named value in both forms — behind the window's head
moment is marked stale on its record and counted in
``workersStale`` beside the running figure, never in
it; the series and the point read keep the structural
counts, as the fold's do. The record's desks are the
house's declared population (GR #1436, ``house_desks``
below, statefold.HOUSE_DESKS in SQL form): every desk
of the house stands in the record, working or not; the
desk set is the population plus any foreign desk
standing on a lifecycle-carrying worker (GR #1323's
automatic presence), the counts' desk figure is that
set, and a name carried by no lifecycle — machinery,
a specimen — keys no desk, its workers joining no
desk's list.

Postgres 15 is the floor (the deployment's server;
regexp_instr-era functions are avoided, but the schema
leans on jsonb and recursive CTEs throughout).
"""
from __future__ import annotations

from .stateview_helpers import TABLES_AND_HELPERS_SAMPLES as TABLES_AND_HELPERS_SAMPLES
from .stateview_item_helpers import TABLES_AND_HELPERS_ITEMS as TABLES_AND_HELPERS_ITEMS
from .stateview_facts import FACTS_AND_WALKS_EVENTS as FACTS_AND_WALKS_EVENTS
from .stateview_stage import FACTS_AND_WALKS_STAGE as FACTS_AND_WALKS_STAGE
from .stateview_lifecycle_walk import FACTS_AND_WALKS_LIFECYCLE as FACTS_AND_WALKS_LIFECYCLE
from .stateview_gpu_walk import FACTS_AND_WALKS_GPU as FACTS_AND_WALKS_GPU
from .stateview_channel import FACTS_AND_WALKS_CHANNEL as FACTS_AND_WALKS_CHANNEL
from .stateview_items import ITEMS_AND_FIGURES as ITEMS_AND_FIGURES
from .stateview_subjects_direct import SUBJECTS_DIRECT as SUBJECTS_DIRECT
from .stateview_subjects_walks import SUBJECTS_WALKS as SUBJECTS_WALKS
from .stateview_subjects_standing import SUBJECTS_STANDING as SUBJECTS_STANDING
from .stateview_subjects_desks import SUBJECTS_DESKS as SUBJECTS_DESKS
from .stateview_series import SERIES_AND_VIEW as SERIES_AND_VIEW
from .stateview_initial import INITIAL_VIEW as INITIAL_VIEW

TABLES_AND_HELPERS: tuple[str, ...] = (
    TABLES_AND_HELPERS_SAMPLES + TABLES_AND_HELPERS_ITEMS
)

FACTS_AND_WALKS: tuple[str, ...] = (
    FACTS_AND_WALKS_EVENTS + FACTS_AND_WALKS_STAGE + FACTS_AND_WALKS_LIFECYCLE + FACTS_AND_WALKS_GPU + FACTS_AND_WALKS_CHANNEL
)

SUBJECTS: tuple[str, ...] = (
    SUBJECTS_DIRECT + SUBJECTS_WALKS + SUBJECTS_STANDING + SUBJECTS_DESKS,
)

#: The schema, in application order.
SCHEMA_STATEMENTS: tuple[str, ...] = (
    TABLES_AND_HELPERS + FACTS_AND_WALKS + ITEMS_AND_FIGURES
    + SUBJECTS + SERIES_AND_VIEW + INITIAL_VIEW
)
