"""The worktree assignment pool (GR #1731, staged
against GR #1506): prepared worktrees assigned to seats
as the system's own act. This module carries the
pool's substrate and its journal derivation; the
pool's acts — prepare, release, cycle — stand on the
domain layer (``domainpool``, GR #1958, the re-homing
GR #1506's closing record named), and the dispatch
takes a prepared tree from the pool and binds it to
its course in the dispatch act (``domaindispatch``,
GR #2246), running on this substrate, the take
written through the same bridge. The journal actor
that ran the acts here retired in the #1958 crossing.

The Author's idea, in GR #1506's record (her words,
2026-12-19): "a series of worktrees that can be quickly
cleaned up and synced with main and a sorting queue to
assign the worktrees to workers." Her Question 8 answer
settled the piece's standing — set it up as a system in
the rebuild — and her seating note governs its shape,
verbatim: "It should be self seating for remote agent
surfaces, with assignment managed by the issues board
and proper triaging." A surface seats itself: it reads
the board, takes its claim at the trigger (GR #1729's
derivation), and takes its tree from this pool in the
same act. No desk's hand places a worker in a tree.

What stands here:

- **The pool.** Per repo, the pool's standing dirs
  are the surface's seat slots under the library
  system's bucket (``worktrees/<repo>/slot-<n>``,
  GR #2361's slot form) — one standing dir per seat
  in the repo's configured arrangement, each holding
  its tree, its install, and its scratch — created,
  synced, and reaped by this system, not by each
  seat ad hoc. A prepared tree stands clean at
  ``origin/main``, verified: the reset is the pool's
  first discipline (GR #1506's hazard — a standing
  checkout silently diverged is the wedge the house
  has already paid for), and a tree whose reset
  cannot be verified is quarantined, never handed
  out on a hope. A free slot's scratch is cleaned
  in place by the fill's acts between occupants;
  no act removes a slot dir.
- **The assignment (the journal form's account).**
  Assigning a tree was the pool's act, journaled as it
  happened: ``worktree.prepared``,
  ``worktree.assigned``, ``worktree.released``,
  ``worktree.quarantined`` — the movement vocabulary
  ``pool_change`` below still derives, and the domain
  write side's bridge still consumes
  (``domainwrite.worktree_movement``), which is the
  path the acts took across. The domain form's
  division: the fill prepares and releases
  (``domainpool``), the assignment is the draw's act
  (``domainassign``), and the dispatch's take is the
  third act the pool's first standing lacked (GR
  #2246) — the dispatch binds a prepared tree to its
  course in the tree's slot, stands the course's
  branch in it, and binds the row to the course at
  the slot tree's path, so a seat's tree is the
  pool's tree, prepped ahead, and its storage the
  slot's. No lease stands on a tree. A release
  remains the reset act: the seat's branch deleted,
  the tree cleaned and back at ``origin/main``,
  verified before the release stands; a tree that
  fails the reset is quarantined.
- **The derivation.** The pool's standing state is a
  derivation of the journal, in claiming's form
  (GR #1729): :func:`pool_change` states the movement
  one envelope effects, pure over the envelope; the
  standing projection applies it in the append's
  transaction (``standing_worktrees``); a prime
  re-derives it from the whole log; the JSONL store
  folds on the ask. The pool's state is therefore
  readable from the board's own surfaces — the
  journal's readers read rows, never ``git worktree
  list`` — where the router once read git's registry
  live and the library helper prepared trees outside
  the system (GR #1716's D6).

What this build adopts, named: the library helper's
buckets and index discipline (the pool's trees stand
in its ``worktrees/<repo>`` bucket, created through
``git worktree`` on the repo's primary clone, as the
helper creates them); the claims system's expiry form
(the two-hour lease, sweep-proven there); git's own
worktree registry as the substrate the acts run on —
the registry is the mechanism, never the record.

**The placement rider, settled at GR #1958.** The
question this build left open — which standing
process drives the cycle — is settled by the
deployment act that stood the domain fill up: a
runner among the internal writers, under the
deployment's supervisor discipline beside the domain
consumers. The Adapter placement would consume the
same acts unchanged; the settlement is recorded on
GR #1958's face where the act stands performed. The
cycle stands as an invoked act in the domain form
(``gameright signal worktrees cycle`` over the domain
layer), and the deployment's runner is that act on
its interval.

**The binding act, GR #2246.** The pool filled once
at its stand-up (GR #2137's registration) and was
taken zero times in the eight hours that followed
(GR #2137's charged reads), because the house's work
binds to course-named trees and no act made a
prepared tree a course's tree. The cure is the take
in the dispatch act above — not the pool's removal:
step 4 of the stoppage course first retired the
pool on that misread, and the Author's correction
the same day (\"That wasn't supposed to be retired.
It was supposed to be implemented.\") reversed the
retirement and charged the implementation this
docstring states. The runner's interval and the
cycle it drives stand as the placement rider
settled them.
"""
from __future__ import annotations
from .changes import (
    ASSIGNED,  # noqa: F401
    DEFAULT_LEASE_SECONDS,  # noqa: F401
    DEFAULT_POOL_SIZE,  # noqa: F401
    PREPARED,  # noqa: F401
    PoolChange,  # noqa: F401
    QUARANTINED,  # noqa: F401
    RELEASED,  # noqa: F401
    apply_pool_change,  # noqa: F401
    fold_pool,  # noqa: F401
    pool_change,  # noqa: F401
    read_pool,  # noqa: F401
)
from .ops import (
    PoolConfig,  # noqa: F401
    PoolRefusal,  # noqa: F401
    RepoPool,  # noqa: F401
    WorktreeOps,  # noqa: F401
    default_config,  # noqa: F401
    load_config,  # noqa: F401
    now_seconds,  # noqa: F401
)
