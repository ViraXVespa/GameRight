## The reconciler noticing and the launcher (GR #1822)

The reconciler exists so divergences no signal
announces still get corrected; the noticing exists so
its existence is itself standing state, readable
without reading its code. It stands in the read
layer, in two members of the prepared document.

The first is the **conditions**: the divergences the
reconciler watches for, stated as standing state —
one row per standing instance in the
`standing_conditions` view, carried in the document's
`conditions` member and its own panel. Each row names
the condition in the audit's plain words, the table
and row the instance stands on, the row's natural
key, its ground in plain words, and the moment the
ground dates from. The four classes are the
reconciler's own — stale-claim, orphaned-job,
stranded-worktree, stranded-resource — and the house
order's branch stands beside them
(`order-nonconformance`, GR #1558: work standing
open outside a standing order's pool); each reads
its holder's or worker's standing whole: finished in
the tables, died under the launcher, or open with no
sign of life. That third form is the build's reason:
the corrected audit on the card proved divergences of
these classes whose holder or worker never lands in
the tables as finished at all, so the branch's
narrower query cannot see them — "never happened" has
nothing to do with "can be detected." The condition
stands readable either way; the ground states which
form the instance presents.

The second member is the **corrections**: the
reconciler's own acts, persisted in the
`reconciler_corrections` table in the pass's own
transaction — kind, table, row, ground, and the
moment — and carried in the document's `corrections`
member, newest first. A correction that stands
unrecorded cannot happen; a clean pass adds nothing.
The census carries the noticing as counts by class
beside the corrections' total. The page's work panel
renders both members in the standing-record grammar —
the conditions named with their grounds, the
corrections as counts by class with their recent
grounds — never a firing count.

The standing-conditions slice (GR #1945–#1948,
GR #1951) extends both halves. The conditions view
gains four branches in the same form. A heavy-cpu
queue entry standing started past its class's bound
is `heavy-job-overrun` (GR #1945): the bounds are the
classes' own — thirty minutes for a suite, a release
check, or a fingerprint run, sixty for a media
render, ten for a gate — and the ground states the
elapsed run against the bound, so a heavy job's age
is the system's fact, not a discovery someone makes
by hand. The composed census standing unrefreshed
past its bound (five minutes) behind the domain's
newest movement is `census-disagreement` (GR #1946);
its count form — the composed workers panel against
the standing set it prepares — is evaluated by the
reconciler's pass, since the view stands before the
prepared panels in the read layer's standing order.
A seat quiet past the family's bound whose row states
no ground — its quiet deriving as the local-course
remainder, the ground that states no wait — is
`quiet-seat-residue` (GR #1947, narrowed by the
finish-path ruling to the residue alone: a row open
past an end the machinery missed, GR #1950 its ground
truth). And a seat whose end stands observed in the
surface member while its row stands open is
`unclosed-end` (GR #1951) — which the pass does not
merely notice but closes, as the fifth correction:
the worker's standing set finished, its open Job
closed as finished at the observed end, its claims
released, all in the pass's transaction with the
observed end as the correction's ground. No desk hand
and no seat act stands in the finish path; the desk's
hand-appends of 2026-12-24 stand as the last of their
kind.

The firing classes — overrun, disagreement, residue —
are carried by the pass to main through the wake
fabric: one `standing-condition` wake row per
standing instance, keyed by the condition, its
subject, and the instance's identity (the moment the
ground dates from; for the census freshness form, the
stale composition's generation, so movements landing
behind a dead refresher do not fire per movement),
its NOTIFY fired inside the pass's transaction and
delivered at its commit. A condition that stands
across many passes fires once; one that clears and
stands again fires again. The default is silence:
agreement, grounded quiet, and jobs inside their
bounds are non-events no one reads. GR #1948's
generated-class condition stands retired by GR
#1929's landing — the automated course carries
merge-up, regeneration, and bank unattended now, so
the class is the course's to cure or escalate — and
no branch for it stands in the view; the retirement
is recorded on its card.

"No sign of life" is the read layer's aged standing,
stated on the worker's own row: a worker's last
movement is the newest trace it leaves anywhere in
the record — its row's current version, its Jobs'
starts and finishes, its claims, its flag stops — and
the head is the record's own latest movement, never
the wall clock, so the prepared state changes only
when the record changes. A worker stands aged when it
stands open, is no desk or Orchestrator root (the
assignments table names the roots; a root's silence
is its standing), stands under no open flag stop (a
stopped worker never ages — the stop explains the
silence), and its last movement stands more than the
stale age — 7,200 seconds, the fold's own weighing
(GR #1365) — behind the head. A movement landing on
the worker un-ages it at the next refresh.

The launcher is the noticing's second half, and its
split is the card's: the house's own processes can be
wrapped, the runtime's own seat-spawning cannot, from
inside. For the wrapped half, `domainlaunch.py`'s
`DomainLauncher` holds a worker's identity and runs
its process in the foreground: the worker's row
stands opened in the write side's started form before
the call (a row already standing open is adopted, not
re-opened), and the ending is written through the
write side's `worker_exit` in the act — a clean exit
writes **finished**; any other exit writes a new
standing, **died**, with the exit state standing on
the row (the code, the signal by name, or that the
process could not be started), the pair held by a
check on the row: the exit state stands exactly on
died rows. The Job closes in the same act — finished,
or died with the exit state as its proof — the claims
clear as at any close, and the NOTIFY fires in the
act, so the desk learns of the death from the
record's own signal. The condition stands in the
noticing named **died-unexpectedly**, its ground
carrying the exit state. Its consumer is the revival
rule: the desk attempts the revival into the stopped
seat's own conversation while the seat still stands.

For the runtime's seats, the bounded form stands as
the card states it: the same condition, noticed by
reading — a worker row standing open with no sign of
life, its ground stating that it is noticed by
reading. The two forms are not smoothed into one:
what the house wrapped, the record knows in the act;
what it cannot wrap, the record states as a read.

The bounded form gained its prevention in GR #1882.
The runtime's own records state a seat's end — the
completion handoff the runtime writes into the
parent's transcript at the seat's finish, and the
seat's own transcript silence past the declared
heartbeat interval for its death — and the runtime
adapter has always derived both. The runtime intake
(`domainruntime.py`) lands those derivations on the
domain layer: the finish through the write side's
event writer, the death through the launcher's own
terminal write (`worker_exit`), its exit state
naming the standing open flag stop's species where
one stands — a stopped worker never ages in the
noticing, the stop explaining its silence, so the
flag-stopped seat's ending is this write's to land —
and otherwise the silence itself, with the last sign
of life it stood at. Two guards read the domain row
first: a row already standing terminal takes no
second write, and a seat parked on the relay (GR
#1821) is landed nothing — its silence is the park,
not an ending. The noticing stands unchanged behind
the cure, the guard for whatever the runtime's
records themselves cannot state; the census form
re-run reads the silent-end class contributing no
rows the mechanism's own course leaves behind.

Adoption rides the standing deployment update, as
every domain build's does: the deployment's runners
construct the launcher as they construct the
consumers, and the read layer's new panels and
columns stand on the live deployment when its read
layer is re-stood. This build made no live write.
