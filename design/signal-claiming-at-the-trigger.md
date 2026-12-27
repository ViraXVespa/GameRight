# Claiming at the trigger (GR #1729)

Status: record
Read when: signal — Claiming at the trigger (GR #1729)

The record of claiming's journal form. The settlement —
claiming is programmatic — stands; its landed journal
build stands retired with the old layer (GR #1729's
face, comment 7962290869). The live form: a claim is
the issues row's own `claimed_by` / `claimed_at` pair,
stamped by the assignment transaction (GR #1766's
`assign_next`) in the same statement that seats the
worker and opens the Job; the write side carries claim
state from GitHub's own events into the same columns,
and nothing in the live system derives a claim from a
journal fold, because no journal stands in the live
system. What follows stands as the journal form's own
account.

Claiming happens programmatically when a journal event
triggers work on an issue, managed entirely through the
journal's own store — there is no separate claims
ledger. The design stands in
`gameright.signal.claiming`, and the standing projection
carries it: a `worker.started` event naming an issue
effects that worker's claim on the issue **in the
append's own transaction**, and the worker's
`worker.finished`, `worker.departed` or `worker.died`
releases it. A take never displaces another worker's
live hold — the first live hold stands, and a colliding
take stands in the log as the attempt it was; a release
by a non-holder changes nothing. History's claim
events — the take and release kinds the retired gate
appended, and the forms the GitHub adapter derives from the
boards' claim comments and labels (a comment-form event
names its holder in its refs' author; the label form
names none, and its hold stands unnamed) — so a journal
primed from its whole log derives the claims its record
actually carries. The derivation is one, over the one
source: the projection's `standing_claims` rows, keyed
by repo and issue number in the journal's own repo form.

**Notifications.** A claim change is announced on the
journal store's own notification mechanism, per backend,
and the bounds are the backends' own:

- **PostgreSQL** (the flagship store — the one the design stands on; the house deployment's journal): the
  append issues `pg_notify` on the channel
  `gameright_claims` inside the append transaction — a
  change announces exactly when it commits, never
  before — and `PostgresJournal.subscribe_claims()` is
  the LISTEN side. This is SQL notifications in the
  full sense: any process connected to the store hears
  a claim the moment it stands or falls.
- **SQLite** (an afterthought backend, for small standalone deployments): the store
  offers no cross-process notification, and the design
  names that bound rather than papering it — the
  derivation is identical and in-transaction, listeners
  registered in the appending process
  (`SqliteJournal.add_claim_listener`) are called after
  the commit, and any other process reads the derived
  rows, which are never stale past an append's commit.
- **JSONL** (the interchange form): the file stands no
  projection, so `standing_claims()` folds the log on
  the ask — the derivation's rules, computed at read
  time; a typed store over a JSONL journal's sibling
  database answers no holders, the bound named in its
  code rather than filled from a second ledger.

**The composed read, re-homed.** The serve's `/claims`
route (GR #1691's composition, re-homed) answers the
derivation in one request: the standing claims whole,
with a span stating the seq the derivation stands
through and how many claims stand. There is no scan and
no window — GR #1691's window existed to bound a fold of
the log, and the derivation has nothing to bound — so
the core ledger's scan-bounded state retired with it:
no hold stands beyond the read's span, because the read
has no span to stand beyond. A repo standing under the
deployment's privacy marks contributes no claim rows.

**What retired.** The typed claims table (its fold of
comment grammar at the boundary, and its write-through
from the router) is gone; the router's claim book stands
as stall machinery alone. The claim gate's
assignment-form acts are retired — the hand claim and
release on an assignment-form board decline in plain
words — and the gate's journal-token leg retired with
the append it authenticated; the door Row derivation
served the act's journal event and retires as a claiming
gate with the acts. The comment-form claim acts stand:
they are board-side, and never had a journal leg. The
core ledger's assignment-form read stands re-homed on
the derivation: a derived hold stands on the derivation
alone (the assignment field corroborates; it does not
constitute), an assignment with no derived hold reads
unrecorded, and an assignment standing over claims all
lapsed is the fossil the sweep clears. The live
deployment's adoption of the derivation — its journals
re-priming onto the projection — is a later act, named
here and not performed by the build that lands this
design.
