TEXT = """**The manifest states the measured cost.** The
specimen's manifest recorded a rate-counter delta of
~10 calls against ~53 pages actually fetched, and that
figure stood unverified — a shared pool's counter moves
for every consumer drawing on it, and its delta over a
window is not any one pull's cost. The shipped manifest
therefore counts what the pull itself does: every
request it issues, by endpoint and page, is recorded as
it is made, and that count is the pull's cost, stated
as ``requests_issued``. The rate counter is still read
before and after — two measurement calls, named as the
measurement's own in the manifest — and its readings
stand in the manifest as the observation they are,
beside the count they do not replace. The specimen's
figure is named in the manifest as superseded by this
measurement, so no number ships unmeasured.

**The catch-up takes a watermark form (GR #1802).**
The outage case is not a second full pull: a catch-up
is bounded by the outage's length, and a whole-corpus
re-pull spends the whole corpus's cost to close a gap
that may hold a handful of records. The bound is the
**watermark** — the newest ``updated_at`` the repo's
landed corpus already stands at, read from the domain
tables themselves at the catch-up's start (the issues
table's standing maximum; the comments' landing is
judged against the same instant). No new store: the
tables are the record of what has landed, and the
watermark is a fact read off them — a fact the corpus
rows carry from this build, the write side's upserts
landing each record's own ``updated_at`` monotonically
beside its state. A gap pull asks the two endpoints
with ``since=<watermark>`` — the platform's own delta
parameter — walked by the same Link-header form and
counted the same way, and lands through the standing
landing unchanged: a gap pull is the pull with a
bound, not a second landing path. The bound is
inclusive and the landing idempotent by natural key,
so the boundary records re-land harmlessly — the
overlap is the form's correctness margin, deliberately
paid (a page or two) in place of the full walk. The
landing walks the corpus in ``updated_at`` order, so
the tables' standing maximum is always a landed
prefix's maximum: an act interrupted mid-landing
leaves the watermark at a record that stands, and
everything unlanded stands after the bound. What the
form does not close, named: a hard deletion leaves no
record to update and no pull short of the full walk
sees it, and a gap comment whose issue stands outside
the gap is counted and lands nothing, under the
standing rule — the full re-pull reconciles both.

The catch-up carries one further leg, for the rows
the bound cannot reach at all (GR #1917): a row
standing without its stamps — no ``opened_at``, or
no ``updated_at`` — has no key the ``since`` bound
can match, because the bound asks by the very
stamps that stand missing; a corpus landed by a
migration's carry can stand full of such rows, and
no gap pull, however often run, returns one of
them. So the catch-up reads **eligibility** off
the tables beside the watermark: every number
whose row, in either corpus table, stands undated
is re-read from the platform by number, regardless
of the watermark, and lands through the standing
landing in the same act — one counted request per
number, stated in the manifest with its own
reconciliation (eligible, re-read, still undated,
by number). The write side's upserts make the
re-read safe to land: a null stamp fills from the
record, a standing stamp never moves. Where every
row stands dated — the standing case — the leg
asks nothing and states so in the manifest, so the
class cannot stand silently again: an undated row
is named by the first catch-up that follows it,
and healed or counted absent (a hard deletion,
whose full re-pull reconciliation stands as
above).

**Initialization, and the catch-up.** :func:`initialize`
is the setup act's per-repo step: it stands the schema
(``domainschema.apply_schema``, the schema's own
one-act form) and populates the repo where it stands
unpopulated — the new-server case, decided from the
tables' own state. A repo already populated is named
and left alone: re-pulling a standing server would
make the pull a schedule, which the charter forbids.
The whole act — schema, population, read layer — is
the setup act's: a deployment's stand-up names it
(``setup.run_setup``, where the deployment declares
the domain layer by its ``domain_init`` declaration),
and the operator's ``signal populate`` command
performs it, at stand-up and after. The outage case
is the operator's explicit act — :func:`populate`
itself, or the command's ``--catch-up`` — because
only the operator knows a gap stands; it takes the
watermark form above. Where no watermark stands — a
corpus landed before the tables carried ``updated_at``
— the catch-up refuses in plain words rather than
guessing a bound, and names its cure: the full
re-pull, the command's ``--full``, the reconciliation
of last resort, which lands the corpus whole (its
``updated_at`` with it) and is not the catch-up's
shape. The pull is idempotent by the write side's
natural keys, so a catch-up re-lands current state
whole and double-records nothing.

"""
