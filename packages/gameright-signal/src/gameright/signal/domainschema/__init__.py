"""The domain schema (GR #1764): the settled SQL design's
tables, standing in the database's own form.

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper, locked by her word:
"Okay. I think this all makes sense now. Let's lock it in
and see how it lands."). What the journal built — one
generic events table as the record, everything readable
derived from it by a hand-maintained projection — is a
database simulated inside a database. This module is the
other shape, as DDL:

- **Current state is the record**, held in typed domain
  tables — one table per kind of thing, with real columns,
  foreign keys, and CHECKs. A lifecycle is columns and
  timestamps on the row, not a sequence of event names to
  replay.
- **History is the database's own product**: a history
  twin per mutable table (same shape plus the closing of
  its ``sys_period``), written by a BEFORE UPDATE OR
  DELETE trigger in the change's own transaction. "What
  happened, in order" is ``ORDER BY lower(sys_period)``;
  "state as of T" is ``sys_period @> T`` across live and
  history. No replay exists anywhere in this schema.
- **Rules are constraints.** A claim is one holder slot
  on the issue row (``claimed_by`` / ``claimed_at``, a
  pair that stands or falls together); a finished queue
  entry carries both its timestamps; a failed one carries
  its error — each enforced by the database on every
  write path at once, not by a check each writer must
  remember to perform.
- **Derivations are read, never stored.** ``is_claimed``
  and ``can_claim`` stand as expressions in the
  ``issue_claim`` view — computed at read, never a second
  truth standing beside the row they describe.

What stands here is the schema and its proofs only: no
writer, reader, or consumer (the series' later builds —
the write side is GR #1765, claiming and assignment
GR #1766, the read layer GR #1767). The schema stands up
on the flagship's terms — PostgreSQL's native forms
throughout; nothing in it is shaped down for the
afterthought backends, whose inheritance is the draft's
fourth open question and stays open, as do the other
three (the raw intake, history retention — the twins
here carry no retention act — and logical decoding's
adoption condition).

The questioned three: ``deliveries``, ``components``,
and ``evaluations`` entered the draft by inheritance
from the typed store's self-administration, and the
Author marked them questioned (2026-12-22: "I have no
idea what any of these three are or why they exist.").
Of the three, only ``deliveries`` is constructed here —
the design's one settled mechanism names it: the outbox,
the only event-shaped table, rows written in the same
transaction as the work they announce. ``components``
and ``evaluations`` are NOT built: no settled mechanism
in this build names them, and they stand questioned on
GR #1764's face for the recreation to strike or keep.
Building them anyway would settle by construction what
the Author left open.

Parentage is the Author's corrected two-column form: a
relative key (``parent_id``) and a derived level int on
the row — the level derived from the parent's level by
the row's own trigger at insert and at re-parenting. No
recursive walk for the ordinary questions, no maintained
root column, no path type: the key says whose, the level
says how deep. The pair stands on the two tables whose
rows nest: ``workers`` from this build, and ``issues``
— the sub-issue relation is the issue table's nesting,
and its pair was completed by the write side's build
(GR #1765), whose relation events (``sub_issues``) land
on it: the schema as first built gave issue parentage
no home, and a relation the ingress carries cannot land
on a column that does not stand. The completion is the
pattern's own form, stated here so the schema stands in
one module whole. There is no desks table and no claims
table: a desk is the workers table's root row, and the
facts that are really assignment facts (a bound
repository, a seat cap) live in ``assignments``, the
table whose distinct function is dictating the issue
assignment relation and its limits — and which also
names the desks and Orchestrators who are parties to
that relation.

The relay amendment (GR #1821) joins the schema in the
schema's own forms: ``relay_entries``, one row per
exchange between a worker that cannot continue and the
desk it asks — the message, the answer written to the
same row, the answerer, the two moments, the answer
triple standing or falling together as the claim pair
does — and the worker row's ``direction_relay_id``, the
flag the asking worker carries for exactly as long as
its wait stands, null at rest, its parked state derived
at read in the claims idiom (the read layer names the
state ``direction_requested``, the Author's provisional
name settled there). The flag's foreign key is joined
after both tables stand, as the worktree queue's job
reference is: the two tables name each other. A column
joining a table that already stands in a live database
is carried by idempotent ensures in the statements'
standing order below — ``CREATE TABLE IF NOT EXISTS``
cannot add it — so applying the schema to a standing
database and to a fresh one lands the same shape.

The wake amendment (GR #1855) joins in the same
forms: ``wake_entries``, one row per event of the
classes the orchestrator's job turns on, written by
the occasioning write in its own transaction — the
relay entries' append shape, a disposition pair
standing or falling together as the claim pair does.
The wake itself is no row: it is the NOTIFY the
occasioning write fires on the wake channel, and the
row is the record the wake ends in.

The shadow amendment (GR #1187, slice S1 under
GR #1925) joins in the same forms:
``assignment_shadow``, one row per shadow computation
of the assignment record — the would-be seating a
named draw behaviour computed under a savepoint it
rolled back, or the leg it stood on, the pair
standing or falling together as the claim pair does —
and the grading the row's second half carries when
it lands, its triple standing or falling together
likewise. The row is written once and graded once,
so the twin stands beside it: the grading is an
update, and the computation as first written is the
twin's record.

The surface-observation amendment (GR #1957) joins
in the same forms: ``surface_observations``, one row
per movement the Surface Monitor derives from a
surface's own session records — a worker's lifecycle
and current act, provenance observed, keyed by the
Monitor's own source key so the same movement derived
twice lands once. The rows are written once and never
rewritten, so no twin stands beside them; the read
layer derives each worker's standing observation
(newest movement, current act, lifecycle state) from
the rows as they stand.

The standing-conditions amendment (GR #1945–#1948,
GR #1951) joins in the same forms: the wake table's
kind set gains ``standing-condition`` — the
reconciler's firing for a condition that stands in
the read layer's conditions view past its bound —
and its object rule learns the one kind that names
no single row: a census disagreement's object is the
composition itself, carried in the row's subject and
refs, so a standing-condition row may stand with no
object reference where every other kind carries
exactly one. The widening lands on a standing
database by the constraint amendment below, which
replaces the two checks in their widened, named
form; on a fresh database the spec states them.

The chains amendment (GR #2138) joins in the same
forms: ``pushes``, one row per push — the event
itself beside the effects it lands, carrying the
delivery's stated facts under its natural key
(repository, ref, after-head), written once and
never rewritten, so no twin stands beside it — and
the wake table's kind set gains two kinds:
``principal-comment``, a comment landing by the
deployment's declared principal (the one comment
class the design carries as first-class; the layer
holds no comments table, and the row is a record of
the landing, never state), and ``claim-refused``, a
claim judgment refused, the attempt standing in the
record as the attempt it was (GR #1729). The
widening lands on a standing database by the
constraint amendment in the statements' standing
order; on a fresh database the spec states it.

The adoption amendment (GR #2048, carrying
GR #2016) joins in the same forms:
``schema_standings``, the schema's own standing
record — one row, no twin, written by the apply
itself in the apply's transaction: the fingerprint
of the statements the database last adopted, their
count, and the moment. The apply also gains its
lock: a transaction-scoped advisory lock keyed to
the schema, taken first, so a concurrent twin apply
waits and lands as a no-op re-statement rather than
the violation GR #2016 recorded. The record is the
ground the read layer's ``schema-unadopted``
condition reads: code carrying one fingerprint
standing deployed against a database whose last
adoption was an older form is pictured, not
discovered by traffic.

The adoption's apply is re-formed (GR #2210) after
its first standing failure: an adoption whose
statements changed the standing-conditions
composition timed out on every cycle of the
deployment's bound, because the apply re-stated
every statement in one transaction — each ALTER,
trigger pair, and view replacement taking its
relation's exclusive lock whether or not anything
had changed — and one standing open transaction
anywhere in the set (a consumer whose cycle holds
its transaction across long work, the species
GR #2134's finding named) stalled the whole apply
for the holder's remaining life. The apply is now
a diff, in the read layer's act form (GR #1889):
the standing record is read first, and where it
already names the build's fingerprint the apply
stands down having taken no lock on any domain
relation; where it does not, each statement whose
object already stands is skipped on a catalog
probe that takes no domain lock, each statement
that runs commits before the next begins, and the
record's write still closes the apply, so the
record names only a schema that stands whole. The
apply's lock is session-scoped, spanning the
apply's whole duration as the transaction-scoped
form spanned the one transaction it rode. The
read layer's apply carries the same form (its own
standing record, its views replaced only where
their deparsed definitions differ), stated in
domainread's own record.

The desk-enrolment amendment (GR #3074, on the SQL
Design desk's verdict) joins in the same forms:
the enrolment record's manner carried to desks —
``desk_parents`` (a desk's registration: the desk
and its parent surface, the standing link the
latest stated row), ``desk_parent_modes`` (a
parent's mode, ``opt-in`` or ``automatic``; the
default is the record's absence, and a parent with
no row reads as ``opt-in``), ``desk_opt_ins`` and
``desk_exclusions`` (the counter-control, which
overrides both modes and lifts by its own record's
lifecycle) — enrolment itself no row anywhere: the
read layer derives it from the records, the
parent's standing enrolment, and the exclusions.
And ``identity_assets``: one row per fetched asset,
its subject a registry key under a foreign key,
its provenance the source and the bytes' digest
standing as a pair on the row, standing derived as
the latest per subject and kind — with the owner
identity standing as its own record in the
registry keyspace (a surfaces row of the owner
kind, seeded by the apply), the row the serve's
owner check reads and the assets' subject names.
"""
from __future__ import annotations
from .apply import (
    SCHEMA_STATEMENTS,  # noqa: F401
    apply_schema,  # noqa: F401
    schema_fingerprint,  # noqa: F401
)
from .ddl import (
    HISTORY_TABLES,  # noqa: F401
    TABLES,  # noqa: F401
    TABLE_NAMES,  # noqa: F401
    TWINNED,  # noqa: F401
)
from .migrations import ISSUE_CLAIM_VIEW  # noqa: F401
from .vocabulary import (
    FIGURE_FLAGS,  # noqa: F401
    TableSpec,  # noqa: F401
)
