# The worktree queue: standing state, the landed first slices

Status: current plan
Read when: signal — the worktree queue: the landed first slices and the standing state

## Standing state: the landed first slices

What stands landed is the design's first five
slices: the assignment pool (GR #2246), the slot
form (GR #2361, slice 1 of the course on GR
#2361's card), the phase choreography
(slice 2), the protocol cutting (slice 3), the
session documents (slice 4), and the
merge-beneath flag (slice 5). Per repo, the pool's standing dirs
are the surface's seat slots
(`worktrees/<repo>/slot-<n>`), their count the
repo's configured seat arrangement (`RepoPool`'s
`seats`, the deployment's figure; the standing size
figure where no arrangement is configured), each
slot holding its tree (`tree/`, clean at
`origin/main` and verified), its install (`venv/`,
standing across the slot's occupants), and its
scratch (`scratch/`), filled by the pool's cycle
(`gameright.signal.domainpool`'s prepare, release,
cycle — GR #1731's acts re-homed onto the domain
layer at GR #1958) on a deployment runner's
interval, its rows in the domain layer's
`worktree_queue`. On the desk's dispatch emission
(`gameright signal emit started`, naming the
course) the dispatch take
(`gameright.signal.domaindispatch`) binds the
repo's oldest prepared tree that verifies — a tree
whose reset cannot be verified is quarantined in
the act — in its slot: the course's branch
(created at the tree's head) checked out in the
slot's tree, the binding written through the write
side (`domainwrite.worktree_bound`), in one
transaction: the queue row re-keyed to the course
at the slot tree's path, standing `taken` with the
take stamped, linked to the holding worker's open
Job where one stands; the take's return names the
slot, so the seat's install and scratch live in
the slot from the act. The assignment draw
(`gameright.signal.domainassign`) takes a standing
row as it stands. Where no prepared tree stands,
dispatch-born creation is the named fallback — its
tree at the course's own path, in no slot — and
the cycle refills the stock behind it. Refusals
are plain and final for the act; the emission
stands first, so a refused dispatch is still a
dispatch on the record, and a repeated dispatch
for a course whose row stands taken reads its own
act back and creates nothing. A taken row returns
by the pool's release on the holder's finish: the
slot returns whole — tree reset and verified in
the slot, the course branch deleted, the slot's
scratch cleaned in place by the release act, its
install left standing — and a tree returning from
outside a slot is adopted into the lowest free
slot in the act. The fill likewise adopts stock
standing outside a slot (the pre-slot form's
`pool-<n>` trees) into free slots as it prepares;
no slot dir is ever removed by the queue's acts.
The reconciler's stranded class carries takes
whose holder vanished. No lease stands on a tree —
a take's age is its row's `taken_at`. The queue's
standing rows read through `gameright signal
worktrees list`, off the domain layer, never git's
registry.

The phase choreography stands on the queue item
(slice 2): a taken row carries the three flags —
`ready`, `in_use`, `job_phase` — as the layer's
own state. The take writes their start (the tree
stands verified prepared, so the row stands
`ready` at phase 0) in the binding's own
transaction, on the dispatch take, the fallback's
binding, and the draw alike. The write side's
phase acts move them from there — a worker's
enter (gated on `ready` standing and the tree
unheld), its advance of `job_phase` within its
phase, and its exit at the boundary, clearing
`in_use` and `ready` and incrementing `job_phase`
in one act — each change firing the item's NOTIFY
on the domain channel at its commit, in the write
side's standing form, so workers listen and
nothing polls. The cycle carries the queue's prep
turn beside its reap and fill: a taken row
standing at a boundary (its Job open, `ready` and
`in_use` both 0) is verified standing on its
branch and stood `ready` again through the write
side. The turn's own content is the protocol
cutting and the session documents, landed as
slices 3 and 4 in this turn's form
(the accounts below) — and a tree
that does not stand is left to the stranded class.
The worker acts stand on the pool command
(`signal worktrees enter | advance | exit`, naming
the course), and the list read carries a taken
row's flags.

The protocol cutting stands on the taken row
(slice 3): the row carries the job's declared
`role` — the role its standing phase runs under.
The dispatch declares the first phase's role in
the course's configuration (`signal emit started
--role`, beside `--course`), the binding writes it
on the row in the take's own transaction, and the
take stands the first phase's cut in the bound
tree. At a boundary, the terminating worker's exit
states the role the next phase runs under where it
runs under another (`signal worktrees exit
--role`), written on the row in the exit's act;
unstated, the standing role carries. The cycle's
prep turn performs the swap: where a role stands,
the turn derives the role's set from the tree's own
corpus — `design/routes.yaml`'s `worktree_roles`
table, read through the house's routes reader —
verifies every named file stands in the tree, and
assembles the cut in the tree's `protocol-cut/`
dir: a copy of exactly the set's files at their
repo-relative paths, headed by the queue's own
record (`cut.md`: the role, the phase, the files),
the previous phase's set replaced whole. No tracked
file is touched: the corpus stands whole in the
tree for the gates the worker runs, the worker's
branch carries none of the cut, and the release's
reset act removes the dir whole, so the slot
returns with nothing of the job left in it. A role
the tree's corpus does not declare, or a set naming
a file the tree does not carry, refuses the take
that declares it (the set verified before the
binding stands, on both take paths) and refuses
the row's prep at a boundary — `ready` stands 0,
no partial cut stands, and the cycle's line names
the refusal. A row with no role declared is never
cut: the cut follows a declaration. The assignment
draw writes no role — it takes a prepped row,
whose role stands empty as stock's does. The list
read names a taken row's role where one stands.

The session documents stand on the taken row
(slice 4): where the row's role stands as the
Gather role (`gather` — the role whose declared
set carries `protocol/slice.md`, the session
machinery's own charter), the prep stands the
Gather phase's session documents in the tree's
root — `session-plan.md`, the session's card, and
`session-context.md`, the context packet the
machinery builds from the card's index. The
preparation is the slice machinery's own acts,
run by the queue: the card by its mechanical seed
(the address judged against the tree's carried
map before anything is written, the written card
read back and judged a second time), the packet
by its expand, from the standing card's index and
from nothing else. At the take, the address is the
dispatch's stated door (`signal emit started
--door`, in door or `door.job` form, beside
`--course` and `--role`): judged against the
tree's carried map and the documents themselves
stood before the binding stands, on both take
paths, so a stated address the map does not
resolve refuses the dispatch whole — no
half-prepared course stands. A Gather dispatch
stating no address takes no preparation: the
preparation follows the address declaration as
the cut follows the role declaration. At a
boundary, the prep turn prepares after the cut,
before `ready` stands: the packet
rebuilt from the standing card in every case, the
card seeded where none stands, addressed by the
row's Job's door where one stands — where no
address stands at a boundary, the turn prepares
nothing and stands `ready` without the documents. A standing card is the session's
state and is never re-seeded over; a preparation
the machinery refuses at a boundary leaves the
row unready — `ready` stands 0, the standing card
untouched, and the cycle's line names the refusal
(`session_refused`) beside the cut's. The
documents stand untracked at the tree's root, in
the cut's form: the queue records no exclude
lines for them, so the release's reset act
removes them whole and the slot returns with
nothing of the job left in it. A row under any
other role, or none, takes no session preparation:
the preparation follows the Gather declaration,
as the cut follows a declaration.

The merge-beneath flag stands on the taken row
(slice 5): the row carries `merge_beneath` (the
flag, 0 or 1 as the phase flags stand checked)
with the pull's record beside it — `beneath_head`,
the origin/main head the queue last pulled
beneath the job or recorded as standing beneath,
and `beneath_conflict`, the standing conflict's
account (the conflicted paths), cleared by the
pull or the worker's own merge that resolves it.
The declaration is the dispatch's: `signal emit
started --merge-beneath`, carried through the
take's binding on both take paths, as the role
is; the assignment draw writes no flag, as it
writes no role. A standing database gains the
columns by the live-column ensures and the flag's
check by its own guarded block; the table stands
untwinned, so no twin ensures are owed. The
queue's act is a turn of the cycle between the
fill and the prep turn, on the fill's fresh refs:
per flagged taken row whose Job stands open, the
queue pulls origin/main into the tree's branch
where main has moved beneath it, and the cycle's
result names the turn's three outcomes beside the
prep's refusals. A clean pull stands as a merge
in the tree, the pulled head recorded on the row,
and the write's NOTIFY fires — the worker learns
of moved ground from the queue, in the act, not
at its own merge. Where the pull conflicts, the
conflicted paths are read, the merge is aborted
— the tree stands as it stood, no half-merge —
and the account stands on the row, named by the
list read while it stands; the worker's own
resolving merge clears it at the next turn, which
records the standing head. Where git refuses for
another cause — the worker's uncommitted changes
in the merge's path, a merge the worker itself
left standing — the turn defers: nothing is
written, the tree is untouched, the refusal is
named on the cycle's line, and the next cycle
retries; a merge already in progress is never
touched. Where main already stands merged into
the branch's head, no pull runs, but the row's
record is brought to the standing where it
disagrees. A tree missing or standing on no
branch is passed by — the stranded class's
ground, not this turn's to cure. An unflagged row
is never pulled, and the write acts refuse a row
the flag does not stand on, naming the miss
(`worktree.merge_not_flagged`) beside
`worktree.merge_no_row` and
`worktree.merge_not_taken`. The pull is the
pool's first commit-creating act; its merge
stands under the tree's repo configuration
identity — the substrate adds none.

The routing variable stands on the taken row
(slice 6, the course's last): the row carries
`routing`, the name of the routing its course
runs under — the phase-to-worker grouping the
dispatch's configuration declared. The
declarations stand in the corpus's
declared-configuration home beside the roles
table: the taken tree's `design/routes.yaml`,
its `worktree_routings` section — a routing's
name mapped to its workers in declaration order,
each worker keyed by the role it runs under and
mapped to the steps it carries. The corpus's own
file declares two routings over the GUIPD steps:
the worked example (`gather-uip-document` —
gather carries [gather], uip carries
[understand, implement, prove], document carries
[document]) and a single-worker routing over the
same steps (`whole-course` — build carries all
five). The declaration is the dispatch's: `signal
emit started --routing <name>`, carried through
the take's binding on both take paths, as the
role and the flag are; the assignment draw writes
no routing, as it writes no role and no flag.
Where a routing stands declared, the take's role
is the routing's first worker's role — the
binding writes it, the take cuts to it, and the
Gather session preparation follows where that
role is the Gather role — and a role stated
beside a routing that names a different first
worker refuses the dispatch: the declaration is
judged whole, never silently overridden. The
routing is verified whole before the binding
stands, on both take paths: the routing declared
in the tree's corpus, every worker carrying its
steps under a role the corpus declares, and every
worker's role's cut set verified whole against
the tree — a defect refuses the dispatch in plain
words and no course stands. A standing database
gains the column by a live-column ensure; no
check joins it — the corpus's declared table
judges the name, as it judges the role's — and
the table stands untwinned.

The prepper serves the declared routing: in the
cycle's prep turn, a taken row carrying a routing
has its standing phase's worker derived from the
routing the tree's own corpus declares — the
workers' step runs flattened in declaration
order, `job_phase` naming the step the phase
stands at, the worker whose run contains it the
phase's worker. The turn cuts and prepares for
the derived role in the standing form, and the
derived role stands on the row in the prep act
itself, beside `ready`. A derivation the corpus
refuses — the routing no longer declared in the
tree's corpus, a worker's role undeclared —
leaves the row unready, its refusal named in the
turn's acts (`routing_refused`) beside the cut's
and the session's. Where the standing phase
stands past the routing's last step, no worker
derives: the course stands at its end, the turn
leaves the row for the reap, and nothing is
prepped for a phase the routing does not carry.
An exit under a routing states no role — the
routing puts the worker's edge — and an exit's
role statement under a declared routing does not
move the derivation; the statement stands as the
unrouted course's act, and governs where no
routing stands.

The measure stands on its own record:
`routing_measures`, one row per completed job —
the routing's name, the course's queue row
(unique: one course completes once, and the
measure is that completion's), the Job it
completed as it stood linked on the row, the
token cost, and the moment recorded. The cost is
the finishing worker's own statement, made by the
completion act beside the phase acts: `signal
worktrees measure --course <course> --cost
<tokens>`, one transaction firing the item's
NOTIFY, standing while the course stands taken.
An unrouted course accumulates no measure (the
miss `worktree.routing_undeclared`); a measure
already standing for a course writes nothing
twice (`worktree.routing_measure_standing`). The
comparison read — `signal worktrees measures` —
reads the record by routing: the completed jobs
counted, their token costs summed, and the cost
per completed job, the measure the sweet spot is
adopted on. The table is new whole in the spec;
the schema adoption stands it on a standing
database as it stands every table the spec
names, and no column ensures are owed for it.

The pool stood live at GR #2137's registration
(2026-12-27); the dispatch binding landed with GR
#2246, after eight hours of dispatching across
three desks with the take unbound; the slot form
landed as the course's first slice under GR
#2361, the phase choreography as its second, the
protocol cutting as its third, the session
documents as its fourth, the merge-beneath flag
as its fifth, and the routing variable as its
sixth and last. The course stands whole: a job
runs its whole course through the queue's
preparation, under the routing its configuration
declares, its measure standing on the record.
The course from these slices to the full form
stages from the workflow above — the lifecycle's
phases as its slices — and files against this
document; the desk's gap statement stands on GR
#2246's
face.

The draw is fed on the desk's standing dispatch
form (GR #2790). A `started` emission naming no
course derives it from its worker id where the id
carries the course form — the remainder after the
desk prefix, where that remainder opens with the
card's number — and takes the tree in the act,
exactly as an emission naming its course does; an
explicit course always wins, and a read-only
worker (the Audit form, which takes no tree)
derives nothing. The binding records the holding
worker's name on the row on every take path —
the dispatch binding and the assignment draw
alike — whether or not the Job link stands, and
the cycle's reap reads the finish from the named
worker where no link stands: a take whose holder
stands finished is reaped by the release act, as
a Job-finished take is reaped, and a take whose
holder stands open on either read is never
reaped on the other.
