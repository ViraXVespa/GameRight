# The worktree queue: the form

Status: current plan
Read when: signal — the worktree queue: the claim, the cut, the flags, the phase prep, cleanup, and the merge-beneath flag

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

**Each phase is prepped in its turn.** The walk
this section follows — Gather, then UIP, then
Document — is the worked example of one routing;
the routing is a variable, and it stands in the
sibling piece ([routing and
scope](signal-worktree-assignment-pool-routing-and-scope.md)).
The Gather worker prepares `session-plan.md` and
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

