# The worktree queue: standing state, the landed first slices

Status: current plan
Read when: signal — the worktree queue: the landed first slices and the standing state

## Standing state: the landed first slices

What stands landed is the design's first four
slices: the assignment pool (GR #2246), the slot
form (GR #2361, slice 1 of the course on GR
#2361's card), the phase choreography
(slice 2), and the protocol cutting (slice 3). Per repo, the pool's standing dirs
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
cutting, landed as slice 3 in this turn's form
(the account below); what else the prep puts in
the tree — the session documents — is slice 4's
content, landing in this turn's form — and a tree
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

The pool stood live at GR #2137's registration
(2026-12-27); the dispatch binding landed with GR
#2246, after eight hours of dispatching across
three desks with the take unbound; the slot form
landed as the course's first slice under GR
#2361, the phase choreography as its second, and
the protocol cutting as its third. The landed
slices still carry none of the rest of the prep's
content: no session preparation, no merge-beneath
flag, no routing variable — slices 4 to 6, staged
on the card. The
course from these slices to the full form stages
from the workflow above — the lifecycle's phases
as its slices — and files against this document;
the desk's gap statement stands on GR #2246's
face.
