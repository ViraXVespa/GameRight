# Worktrees born at dispatch (GR #2246; the pool, GR #1731/#1958, retired)

Status: current plan
Read when: signal — Worktrees born at dispatch (GR #2246)

A seat's second need, beside its claim, is a tree to
work in. The tree is born at the dispatch: the desk's
dispatch emission — `gameright signal emit started`,
naming the course (`--course`) — creates the course's
branch (`seat/<course>`) and its tree
(`worktrees/<repo>/<course>`) from `origin/main` in
one git act, verified (the tree stands on its branch,
clean) before the seat's first act, and the domain
layer's `worktree_queue` records the take in the same
act: a `prepared` movement, then an `assigned` one,
written through the write side's bridge
(`domainwrite.worktree_movement`), so the row stands
`taken` with the course as its name. The act is
`gameright.signal.domaindispatch`, running on the
pool's surviving git substrate
(`gameright.signal.worktreepool` — the ops and the
config shape: a repo's primary clone at the workspace
root, its trees under the library bucket
`worktrees/<repo>`). Refusals are plain and final for
the act — a failed fetch, the course's branch already
standing, the course's path already standing off the
act, an unverifiable result — and the emission itself
stands first, so a refused dispatch is still a
dispatch on the record. A dispatch repeated for a
course whose tree stands on its branch, clean, with
its row taken, reads its own earlier act back and
creates nothing. The bridge links the row's Job
where the worker's open Job already stands; at a
first dispatch it does not yet — the emission's own
ingestion opens it — and the row records the take
without the link. A taken row whose course's work
stands finished is retired by the landing act's tree
removal and the reconciler's stranded class, as both
already stood; no lease stands on a tree — a take's
age is its row's `taken_at`, and the claims system's
expiry judges holds, not trees. The queue's standing
rows read through `gameright signal worktrees list`,
off the domain layer, never git's registry.

The pool's form, retired in this act (its record
stands on GR #1731, #1958, and #2137): per repo, a
standing set of prepared worktrees
(`worktrees/<repo>/pool-<n>`), created, synced, and
reaped by a fill (`gameright.signal.domainpool`'s
prepare, release, cycle) standing on a deployment
runner's interval, the assignment draw
(`domainassign`) taking `prepped` rows. It retired
because nobody took it: GR #2137's charged reads
(2026-12-27) found the queue filled once at its
stand-up and taken zero times in the eight hours
after, across three desks dispatching continuously —
the house's work binds to course-named trees on
course branches (briefs, start records, landing acts,
and cleanup all key on the course name), and no act
existed by which a prepared tree became a course's
tree, so seats ran the raw `git worktree add` the
pool existed to pre-empt. Tenancy follows the course
now; the generic pool does not stand beside the
dispatch form. The draw's own candidates are step
2's derivation (GR #2233's course); the draw reads
the queue's taken rows as they stand.
