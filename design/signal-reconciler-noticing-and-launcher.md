# The reconciler noticing and the launcher (GR #1822)

Status: current plan
Read when: signal — The reconciler noticing and the launcher (GR #1822)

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

The set, reconciled — the response each kind
carries, stated per kind (GR #2046, decided against
the split's original ground; the split itself is
not re-weighed). **Fired by the pass**, a
standing-condition wake once per instance:
heavy-job-overrun, census-disagreement,
quiet-seat-residue (the slice's choice, GR
#1945–#1947) — and stale-course (GR #1976), fired
to its standing consumer, the course — and
open-course-silence (GR #2182), fired to the owning
desk under the re-derived routing, and systemic-red
(GR #2201), fired to the owning desk — and seat-held
(GR #2245), the managed hold's
standing picture: an uncleared flag stop on an open
worker, fired to the owning desk under the same
routing, standing for as long as the hold stands.
The three are the escalation set (GR #2254): each
escalates to main past the standing hour in the
tiers stated below.
**Corrected by the
pass**, no wake — the machinery is the response:
unclosed-end (the fifth correction, GR #1951) and
the finished forms of stale-claim, orphaned-job,
stranded-worktree, stranded-resource (GR #1822's
four; the set is closed on the finished forms,
guarding a finish that never lands on the write
side's own path). **Pictured only**, by the split's
discipline, each with its consumer named:
died-unexpectedly — the desk's revival rule (a death
by a write path already fires its own
`worker-stopped` wake there, so a pass firing would
report it twice; the bounded form's ground states
its standing on its face — noticed by reading, as
the card's split states); the four conditions' died
and aged forms — pictured under the death, the
primary fact, for the revival act to read whole;
order-nonconformance — a judgement (re-seat, except,
or lift) taken by a reader; wake-undisposed — the
wakes' own consumers (GR #2134: firing it would
write a wake about a wake, itself undisposed in the
same table; the branch names the unclaimed past
their hour so the claim can be taken by reading);
schema-unadopted — the desk by reading (GR #2048:
the schema's standing record carrying a fingerprint
the deployed code does not carry, a schema
amendment landed but unadopted; its cure is the
adoption act itself — the deployment update's
schema step, which applies the landed schema and
the read layer in the course's order and writes
the record the branch reads). The pictured set
stands wider than the firing set by that deliberate
split, now stated per kind here and where the
conditions are derived: a pictured row's kind
carries its response on its face — fired, corrected,
or read.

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

A later slice adds the course's own silence
(GR #2182): `open-course-silence`, a seat whose
observed acts cease past the hour while its course
stands open, in two legs on separate grounds — the
stall (a start derived, no finish, the last act aged
past the hour, no named wait explaining the quiet)
and the never-stood (a row claimed past the
observation bound — three of the Monitor's
whole-root sweeps, GR #2285 — the feed stating no
act for it: a divergence pictured as itself, the
feed's supply being partial, never a death; its
bound is the observation interval's proportion,
not the silence hour, a seat with no act having
no silence between movements to weigh). It is a sibling of
quiet-seat-residue, not a widening: the residue keys
on the row's reported quiet at the backstop age with
no ground; this kind keys on the feed's silence at
the course's cadence with the course as its ground.
The death it neighbours stands pictured, not fired,
in its bounded form under died-unexpectedly — the
process read that would state a runtime seat's death
stands in no store the layer reads; the leg and its
boundary stand in the Surface Monitor's record.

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

A later slice points the same noticing at the board
itself (GR #2201): `systemic-red`, the same failing
check set standing settled on three or more open
pull requests of one repository at once. The
derivation reads the rows alone, in the verdict's
own terms — per open request, the standing head's
check facts judged as `pr_verdict` judges them; the
failing set is the completed facts outside the green
set — and no log text stands anywhere in it: the
signature is the failing check-name set, the finest
the layer carries. A pull request's board runs the
merge result against the base, so a red standing on
the base reddens every open board with the same set
on different heads; the layer holds no main subject
(no row carries main's own runs), so the shared set
is a red main's observable shape in the layer, and
three is its threshold — two boards sharing a set is
a coincidence the house produces innocently, three
identical sets on three heads name the board, not
any one change. Its tiers generalise the flag-stop
pattern: the owning desk in the act (the firing
pass's wake, routed by the member pull request its
row keys on); main as the escalation, fired by the
pass as a second wake for the same instance —
carrying its escalation in its refs, which the wake
panel routes to main — when the red stands
uncleared past the standing hour, the wake fabric's
own unclaimed bound, uncleared read on the
condition's standing rather than on the desk wake's
paperwork; and past main the chain's routing ends —
what stands unanswered at main is a decision main
carries to the Author: not a third tier the pass
fires, and not a consumer the derivation routes to,
but the owner's ruling, which main carries back.
She stands outside the tier, as the authority it
answers to. The tier stands
general over the stop family (GR #2254): the
escalation set — seat-held, open-course-silence,
systemic-red, stated once on the reconciler beside
the firing set — escalates by the one derivation,
an instance of a kind in the set standing past its
bound firing the second wake to main, read on the
condition's standing rather than on any wake's
paperwork, so a stop whose summons was disposed
while the stop itself stands is escalated on the
standing. The bound is per species, from each
kind's own record: the standing hour past the
kind's naming lead-in — the span its condition
already waits inside its stated start (the
course-silence hour; nothing, where the start is
the stop itself) — so the desk's hour runs from
its summons for every kind. A
candidate a later leg derives joins the tier by
joining the set, in the set's own act — the tier
is one derivation, not a method per kind. The specimen stands on
the card: the night of 2026-12-27, five open boards
settled red on {prove, tests} from one landing debt
on main, priced by the Author's screenshot and a
hand log read — two hands performing a condition
this kind now performs.

"No sign of life" is the read layer's aged standing,
stated on the worker's own row: a worker's last
movement is the newest trace it leaves anywhere in
the record — its row's current version, its Jobs'
starts and finishes, its claims, its flag stops — and
the head is the record's own latest movement, never
the wall clock, so the prepared state changes only
when the record changes. A worker stands aged when it
stands open, is no desk or Surface root (the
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
