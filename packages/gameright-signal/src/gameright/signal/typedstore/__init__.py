"""The typed store (GR #1565): the chain's facts in typed
tables, in the journal's own database.

The re-derivation's store form, from the Author's correction
of the hop account (GR #1565's face, 2026-12-20): the journal
was one append-only log with derived caches bolted on beside
it, and the fold machinery existed to compensate — two parity
derivations re-reading an undifferentiated stream and
diverging on schedule (the GR #1539–#1542 family). In the
re-derived form the store carries its facts typed:

- ``typed_issues`` — the boards' standing state as the chain
  knows it: one row per issue, maintained at the boundary by
  both intake paths (webhook payloads table their issue
  object; the reconciliation poll tables its snapshots whole).
- Claim standing is **not** a typed table (GR #1729): it is
  the journal's own derivation — a worker's start on an
  issue effects the claim in the append's transaction, and
  ``standing_claims`` in the journal's database is its row.
  This store creates no claims table and tables no claim
  from board text; its holders answer reads the
  derivation's rows in the same database (see the claims
  section below). The typed claims table this module used
  to carry — fed by parsing claim comments at the
  boundary, a second ledger beside the journal — stands
  retired, and an existing database's copy of it is simply
  no longer read or written.
- ``typed_deliveries`` — delivery as rows: a wake or a signal
  addressed to a desk is an insert; its delivery is a select;
  its acknowledgement is the row's ``delivered_at``. The file
  inbox's write-and-read-back is this table's insert-and-
  select in the same store, without the files.
- ``typed_evaluations`` — the evaluations' own health
  (GR #1562's carried need): every evaluation of a chain
  component records its outcome here, so a dead or refused
  evaluation is a named, counted state the store's readers
  see — a signal by construction, not a silence an audit
  finds later.
- ``typed_desks`` — the desk registry: desk name to the chat
  the platform's delivery addresses. Addressing is data.
- ``typed_components`` — the component and derivation
  registry (GR #1560's carried mechanism): the chain's
  standing components as rows, so the drawn set the page
  renders derives from the store's registry, never from a
  census enumeration.

The journal's events table stands as the movements record —
the history the chain verifies and audits. What retires is
not the record but the compensation: state that the tables
carry is answered by query, in one derivation — the store's.

The store lives in the journal's own database: for a
Postgres journal, the same DSN (the typed tables stand beside
``events``); for a SQLite journal, the same file; for a JSONL
journal, a sibling SQLite file the journal's path names. One
deployment, one database, one derivation.
"""
from __future__ import annotations
from .schema import (
    COMPONENT_SEED,  # noqa: F401
    OPEN_ATTEMPTS,  # noqa: F401
    OPEN_LOCK_TIMEOUT_SECONDS,  # noqa: F401
    OPEN_RETRY_PAUSE_SECONDS,  # noqa: F401
    TypedStoreOpenLockTimeout,  # noqa: F401
)
from .store import (
    StoreBoard,  # noqa: F401
    TypedStore,  # noqa: F401
    open_typed_store,  # noqa: F401
)
