# The worktree queue: standing state, the landed first slices

Status: current plan
Read when: signal — the worktree queue: the landed first slices and the standing state

## Standing state: the landed first slices

What stands landed is the design's first three
slices: the assignment pool (GR #2246), the slot
form (GR #2361, slice 1 of the course on GR
#2361's card), and the phase choreography
(slice 2). Per repo, the pool's standing dirs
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
side. The turn touches no taken tree's contents —
the job's branch carries its work across its
phases; what the prep puts in the tree is the
cutting and session slices' content, landing in
this turn's form — and a tree that does not stand
is left to the stranded class. The worker acts
stand on the pool command (`signal worktrees
enter | advance | exit`, naming the course), and
the list read carries a taken row's flags.

The pool stood live at GR #2137's registration
(2026-12-27); the dispatch binding landed with GR
#2246, after eight hours of dispatching across
three desks with the take unbound; the slot form
landed as the course's first slice under GR
#2361, the phase choreography as its second. The
landed slices still carry none of the prep's
content: no protocol cutting, no session
preparation, no merge-beneath flag, no routing
variable — slices 3 to 6, staged on the card. The
course from these slices to the full form stages
from the workflow above — the lifecycle's phases
as its slices — and files against this document;
the desk's gap statement stands on GR #2246's
face.
