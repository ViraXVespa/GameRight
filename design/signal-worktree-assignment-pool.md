# The worktree queue (GR #1731/#1958; the full form, GR #2246)

Status: current plan
Read when: signal — the worktree queue: the mechanical prepper for the GUIP lifecycle

The worktree queue is the signal chain's mechanical
prepper for the whole GUIP lifecycle (the loop in
[guip.md](../protocol/guip.md)): when a job comes
in it preps the repo(s) and protocol docs the
worker(s) will require, re-preps the worktree at
every phase change, keeps the job's flags, and at
the end cleans the tree and releases its slot. No
worker assembles its own ground: the queue is the
one mechanical hand on a job's file and repo state.

The pool's premise (the Author's correction,
2026-12-27): "I feel like TMPDIR is the wrong way.
The standing pool of worktrees per repo should stay
fixed to whatever seat arrangement a surface has,
so there's no waste leftover to worry about." The
pool per repo is fixed to the surface's seat
arrangement: each seat's slot is a standing dir
holding the seat's own storage — scratch and venvs
live inside the slot, cleaned in place between
phases by the queue's own acts, never created per
act, never left behind. The slots stand on the
home volume because the pool stands there: the
ground the per-act TMPDIR form cured — a small /tmp
that heavy builds outgrow — is preserved
structurally, not re-cured per act.

## The design, in the Author's words

The Author's statement of the design (2026-12-27),
carried whole:

> I should probably thought drop this worktree queue thing since I don't think you understand the scale of it's role in this signaling system.
>
> What it looks like: a mechanical prepper for all of the file/repo stuff anything working on the signal chain may require. When a job comes in, it preps the repo(s) and protocol docs the worker(s) will require.
>
> Here's an example workflow:
> 1. Worker claims issue(s) and subscribes to NOTIFY on worktree queue.
> 2. Issue claim flags to the queue that the worker needs a worktree with its required configurations. (If it's an agent doing an A, C, D, or G flow, it cuts down the protocols and skills to exactly what it needs to complete its predetermined role.)
> 3. (For this example:) Mechanical worktree queue system looks at the supplied configuration requirements and the available static worktree dirs for the repo(s), then assigns the worktree(s) to the worker updates all of its components to the latest main and configures the Gather protocols.
> 4. Worktree queue sets the 'ready' flag from 0 to 1 on the job's NOTIFY item.
> 5. Gather worker sets the worktree's 'in_use' flag and prepares the session-plan.md and session-context.md files for the main worker.
> 6. When Gather completes, the Gather worker terminates and that termination triggers the 'in_use' flag from 1 to 0, 'ready' flag from 1 to 0, increments the 'job_phase' by one, and starts up a NOTIFY for the main UIP worker to trigger when the 'ready' flag swaps back to 1.
> 7. The mechanical worker queue preps the worktree again. It swaps the Gather protocols for the UIP protocols, organizes any 'Before' media or measurements for proves that the UIP will need for its P step, then sets the 'ready' flag from 0 to 1.
> 8. The UIP worker starts up on that flag change, sets the worktree 'in_use' to 1, then completes its work and advances the 'job_phase' as it progresses from U to I to P. On exit, it sets 'ready' to 0, advances the 'job_phase' and queues up the NOTIFY for the Document worker.
> 9. Blah blah blah mechanical worker, cleanup, flags.
> 10. Document worker does its thing using the session-plan doc to update any state docs or issue cards.
> 11. Document finishes, flags fire, mechanical worktree thing sets worktree slot to available and cleans everything up.
>
> It can also have a flag so that if a main merge happens beneath the job, it can auto-pull main and inform the worker if a conflict has appeared.

## The form

**The claim flags the need.** A worker's claim
flags the queue — the job needs a worktree with its
required configurations — and the worker subscribes
to NOTIFY on the worktree queue. The queue reads
the supplied requirements against the available
static worktree dirs, assigns the worktree(s),
updates all components to latest main, and
configures the first phase's protocols.

**The cut follows the role.** Where the job's flow
has a predetermined role — an Audit, a Document, a
Gather pass (her A, C, D, or G flows) — the queue
cuts the protocols and skills down to exactly what
that role needs. The claim's configuration declares
the role; the cut is mechanical, never the worker's
own assembly.

**The flags.** Three flags stand on the job's
queue item in the domain layer; every change fires
the item's NOTIFY — workers listen, nothing polls.
`ready` (0/1): the worktree stands prepared
for the phase the item names. `in_use` (0/1): a
worker stands in the tree. `job_phase`: the job's
place in its lifecycle, incremented at each phase
boundary by the terminating worker's exit, which
clears `in_use` and `ready` in the same act and
queues the NOTIFY the next worker waits on.

**Each phase is prepped in its turn.** The Gather
worker prepares `session-plan.md` and
`session-context.md` in the worktree root for the
main worker (the slice machinery's files,
[slice.md](../protocol/slice.md)). On Gather's
termination the queue preps the worktree again —
Gather protocols swapped for UIP protocols, any
Before media or measurements the Prove step will
need organized — before `ready` swaps back to 1.
The UIP worker advances `job_phase` from U to I to
P; on its exit the queue preps the Document phase
in the same form, and the Document worker works
from the session-plan doc to update state docs and
issue cards.

**Cleanup and release.** When the last phase
finishes, the flags fire, the queue sets the slot
to available and cleans everything up: the slot
returns to the standing stock whole, nothing of
the job left in it.

**The merge-beneath flag.** A job may carry the
flag: if a main merge happens beneath the job, the
queue auto-pulls main into the worktree and informs
the worker if a conflict has appeared. The worker
learns of moved ground from the queue, in the act,
not at its own merge.

## The routing is a variable

The phase-to-worker assignment is a named variable
of the design, not a fixed shape. The Author's
extension (2026-12-27): "These steps were also just
one example routing. We can try different
combinations of GUIPD steps being different workers
to find the sweet spot for token efficiency." The
eleven steps stand as the worked example of one
routing — Gather separate, UIP combined, Document
separate. The queue's prepper serves whichever
routing a job's configuration declares: the GUIPD
steps grouped or split across workers in any
combination, the flags and phase choreography
following the declared routing — a phase boundary
stands wherever the routing puts a worker's edge,
and the queue preps, cuts, and cleans for the steps
that worker carries.

Routings are tried as measured specimens, not
tastes: the measure is token cost per completed
job, by routing. The sweet spot is adopted on that
evidence — the comparison read, not felt.

## Scope: every specialized protocol

The prepper's scope is not the GUIPD routings
alone. The Author's second extension (2026-12-27):
"Also the Audit and Census and anything else we
have specialized protocols for running." The queue
serves every specialized protocol the house runs:
a job declares the protocol it runs under, and the
cut follows that protocol's role — the protocol
set cut to exactly what the declared protocol
requires, no more of the corpus in the tree than
the role reads.

The standing set, censused from the corpus at this
writing: the build loop itself, in its slice form
([guip.md](../protocol/guip.md),
[slice-cycle.md](../protocol/slice-cycle.md));
**Audit**, the read-only investigation, standing
outside the build pool (guip.md; the posture family
in [signal-conventions.md](signal-conventions.md));
**Census**, the measurement act — a structured
read of a named ground whose product is a
measurement, not an opinion (the conventions' own
form; its records stand in the corpus, the trigger
census pair among them); **Document**, the
documents worked as their own scenario (guip-document.md);
and the **blind** run, the input-quarantined
posture (signal-conventions.md). The routing
variable ranges over the set wherever it applies:
a protocol's steps grouped or split across workers
as its configuration declares, token cost per
completed job the measure. The set is read from
the corpus, not frozen here — a protocol the
corpus gains stands served from its landing, under
the same rule.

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
