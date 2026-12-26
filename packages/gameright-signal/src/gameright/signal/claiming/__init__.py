"""Claiming at the trigger (GR #1729): the claim as a
derivation of the journal, managed through SQL
notifications.

Standing note (GR #2037): the journal stores this design
was written against stand archived — the account below is
the design's record. The derivation's rules stand in this
module as pure folds; their standing home is the domain
layer on PostgreSQL, whose append path carries them.

The design of record (the Author's answer to GR #1716's
Question 6, verbatim): "Claiming should happen
programmatically when a journal event triggers work on an
issue. If you're keeping a separate claims ledger, that's
illogical. Claims can be managed entirely through SQL
notifications. If you can't do that currently, you can
and should."

What stands here is that design, in the journal's own
machinery:

- **The trigger is the append.** The journal event that
  triggers work on an issue is the worker's start — a
  ``worker.started`` event naming the issue and the
  worker. When such an event is appended, the claim is
  effected in the append's own transaction, by the
  standing projection (``standing.project`` calls
  :func:`claim_change` and :func:`apply_change`): no
  hand-invoked gate, no claim comment to parse, no token
  to carry. The worker's closing movements —
  ``worker.finished``, ``worker.departed``,
  ``worker.died`` — release the hold in the same form.
  History's ``claim.taken`` / ``claim.released`` events
  (appended by the retired hand act, and derived by the
  GitHub adapter from the boards' claim comments and
  labels) fold under the same rules, so a journal
  primed from its whole log derives the claims its
  record actually carries — the derivation is one, over
  the one source. A claim event names its holder in its
  worker field (the appended form) or its refs' author
  (the observed comment form); the label form names
  none, and its hold stands unnamed, as the old table
  also recorded it.
- **The standing claim is a projection row, not a
  ledger.** ``standing_claims`` stands in the journal's
  own database beside the other standing rows: one row
  per held issue — repo, number, the holding worker,
  its desk, the door its start named, when it was taken
  and at which seq. A take by a second worker while a
  hold stands does not displace the holder: the first
  live hold stands, and the collision stands in the log
  where it happened. A release by a worker who does not
  hold the issue changes nothing.
- **Management is by SQL notification.** On a Postgres
  journal, an append that changes claim standing issues
  ``pg_notify`` on this module's channel
  (:data:`CLAIMS_CHANNEL`) in the append transaction,
  beside the journal channel's own notify, with the
  payload in the form :func:`notice_payload` states; a
  consumer LISTENs through
  ``PostgresJournal.subscribe_claims`` and reads the
  derived rows the notice names. On a SQLite journal —
  the default — there is no server to notify across
  processes: the derivation is identical (same rules,
  same transaction), and the journal notifies its
  in-process listeners (``SqliteJournal.add_claim_listener``)
  after the append commits; a consumer in another
  process reads the derived rows, as SQLite consumers
  already read this journal's standing state. The bound
  is the backends' own, stated where the Postgres store
  states it for its channel: push is Postgres's form;
  SQLite's consumers poll the read. The claim itself —
  the derivation — is backend-identical; only the push
  differs.
- **The JSONL store carries no derivation.** It is the
  export/interchange form and stands no standing
  projection at all; its claims answer folds the log
  through :func:`fold_claims` when a reader asks, and
  no claim stands projected for it between asks.

The pieces this design retires stand named in
``design/signal.md``: the typed claims table (a second
ledger, fed by parsing claim comments at the boundary),
the hand claim gate (the assignment-form acts of
``gameright status claim``, with their journal-append
leg and its token), and the windowed claims fold the
composed read used to ship.
"""
from __future__ import annotations
from .changes import (
    CLAIMS_CHANNEL,  # noqa: F401
    ClaimChange,  # noqa: F401
    apply_change,  # noqa: F401
    claim_change,  # noqa: F401
)
from .notices import (
    ClaimNotice,  # noqa: F401
    fold_claims,  # noqa: F401
    notice_payload,  # noqa: F401
    read_claims,  # noqa: F401
)
