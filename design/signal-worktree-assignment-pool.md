# The worktree assignment pool (GR #1731, #1958)

Status: current plan
Read when: signal — The worktree assignment pool (GR #1731, #1958)

A seat's second need, beside its claim, is a tree to
work in. The pool keeps that need as a system: per
repo, a standing set of prepared worktrees under the
library bucket (`worktrees/<repo>/pool-<n>`), created,
synced, and reaped by the pool itself — not prepared
by each seat ad hoc, and not read off git's registry
live, where the router once read it (GR #1716's D6).
A prepared tree stands clean at `origin/main`,
verified: the reset is the pool's first discipline,
GR #1506's hazard being a standing checkout silently
diverged, and a tree whose reset cannot be verified
is quarantined — removed, its queue row spent — never
handed out on a hope.

The pool's state is the domain layer's
`worktree_queue`: a row stands `prepped` once its
preparation is done, `taken` while a Job holds it,
`spent` when it retires. The fill and the draw meet
on the queue. The fill (`gameright.signal.domainpool`)
prepares, releases, and cycles: a release is the reset
act — the seat's branch deleted, the tree cleaned and
back at `origin/main`, verified — retiring the taken
row and standing a fresh prepped row in its place; a
cycle reaps the takes whose Job stands finished by
the release act, then stands the pool back at its
configured size. Every movement the fill makes is
written through the write side's bridge
(`domainwrite.worktree_movement`), so the queue rows
are the record. The assignment itself is the draw's
act (the assignment act, above): a surface seats
itself — it takes its claim at the trigger (claiming,
above) and its tree from the pool in the same act; no
desk's hand places it. The seat makes its own branch
in the tree it is sent to, as a seat does in any tree;
no lease stands on a tree — a take's age is its row's
`taken_at`, and the claims system's expiry judges
holds, not trees. A take whose worker stands finished
but whose Job stands open is the reconciler's
stranded class: the reconciler spends the row, and
the cycle's prepare adopts the tree it leaves
standing. The acts stand as one command —
`gameright signal worktrees <prepare|release|cycle|list>`
— the list reading the queue and touching nothing.

The placement question GR #1731 left open — which
standing process drives the cycle — stands settled by
the deployment act on GR #1958's face: a runner among
the deployment's internal writers, under its
supervisor discipline beside the domain consumers,
running the cycle on its interval for each repo the
deployment serves. The pool's first form (GR #1731)
ran the same acts on the journal, with the assignment
as the pool's own journaled act under a lease; that
actor retired when the fill moved (GR #1958) — the
journal derivation stands in `worktreepool` as the
journal layer's own read of its historical pool
events, and the git substrate and the movement shape
both forms run on stand there with it.
