# The worktree assignment pool (GR #1731/#1958; the dispatch take, GR #2246)

Status: current plan
Read when: signal — The worktree assignment pool and the dispatch take (GR #2246)

A seat's second need, beside its claim, is a tree to
work in. The tree is the pool's, prepped ahead: per
repo, a standing set of prepared worktrees
(`worktrees/<repo>/pool-<n>`), clean at `origin/main`
and verified, filled by the pool's cycle
(`gameright.signal.domainpool`'s prepare, release,
cycle — GR #1731's acts re-homed onto the domain
layer at GR #1958) standing on a deployment runner's
interval, its rows in the domain layer's
`worktree_queue`. The assignment draw
(`gameright.signal.domainassign`) takes the queue's
takeable rows in the assignment transaction — the
pool's prepped stock, or a dispatch-bound row
standing taken with no Job linked, under the take
statement's reconciled standing (GR #2246, against
GR #2252's re-derivation).

The dispatch take is the pool's third act (GR
#2246): on the desk's dispatch emission —
`gameright signal emit started`, naming the course
(`--course`) — the repo's oldest prepared tree that
verifies (the pool's reset discipline; a tree whose
reset cannot be verified is quarantined in the act)
moves in git's registry to the course's path
(`worktrees/<repo>/<course>`), the course's branch
(`seat/<course>`) stands created at the tree's head
and checked out, the result verified (on its branch,
clean), and the binding written through the write
side (`domainwrite.worktree_bound`): in one
transaction the queue row is re-keyed to the course
— its name the course, its path the course tree's
path — stands `taken` with the take stamped, and
links the holding worker's open Job where one
stands. The bridge links the row's Job where the
worker's open Job already stands; at a first
dispatch it does not yet — the emission's own
ingestion opens it — and the row records the take
without the link. Where no prepared tree stands,
the dispatch-born creation is the fallback, named
as the fallback: the course's branch and tree
created from `origin/main` in one git act, the take
written through the bridge (a prepared movement,
then an assigned one), and the pool's cycle refills
the stock behind it — a pool standing empty at a
dispatch is the fill's lag, not the design.
Refusals are plain and final for the act — a failed
fetch, the course's branch already standing, the
course's path already standing off the act, an
unverifiable result (the tree restored to the pool
in the act where the act can) — and the emission
itself stands first, so a refused dispatch is still
a dispatch on the record. A dispatch repeated for a
course whose tree stands on its branch, clean, with
its row taken, reads its own earlier act back and
creates nothing. A taken row whose course's work
stands finished returns by the pool's release (the
reset act) on the cycle, and the reconciler's
stranded class carries the takes whose holder
vanished; no lease stands on a tree — a take's age
is its row's `taken_at`, and the claims system's
expiry judges holds, not trees. The queue's standing
rows read through `gameright signal worktrees list`,
off the domain layer, never git's registry.

The record this design answers: the pool stood live
at GR #2137's registration (2026-12-27) and was
taken zero times in the eight hours after, across
three desks dispatching continuously — not for want
of stock but for want of this binding act, the
house's work binding to course-named trees while no
act made a prepared tree a course's tree, so seats
ran the raw `git worktree add` the pool existed to
pre-empt. Step 4 of the stoppage course first
misread the absence as the design and retired the
pool in this record's place; the Author's
correction the same day — "That wasn't supposed to
be retired. It was supposed to be implemented." —
reversed the retirement, and this record stands as
the implementation's form: the pool preps, the
dispatch takes and binds, the draw reads what
stands, the cycle refills behind every take.
