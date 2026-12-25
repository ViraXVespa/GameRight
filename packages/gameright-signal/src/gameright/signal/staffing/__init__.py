"""The pool-staffing signal (issue #1056): fire when the open
worker set stands below a pool's standing order while buildable
work for that pool stands unstaffed.

The failure this answers, in the Author's words (2026-12-17
15:43–15:47 CST): "Shouldn't we have like 10+ of those?" / "How
did this happen?" The house's live worker count fell to two in
mid-afternoon with full boards — the morning's programmes landed
in a cluster, their workers dissolved as designed, and nothing
re-staffed the buildable residue. The GPU lane has a signal for
exactly this shape (the smoke-fallback signal); worker staffing
had none, so the emptying waited for the Author to see it on the
page. This build is that signal, in the signal family's form.

The stated form — everything below is read from records; the
module states no pool, order, or board of its own:

- **Pools** come from the record: a list of pool declarations,
  each naming the pool, its owning desk, its boards (repos), its
  standing order (the minimum open workers the pool stands at —
  DepthDriver's CPU pool's "5+ workers until cleared" is an
  order of 5 in this form), its member kind (``worker`` — the
  default — or ``gpu``), and optionally its own hold. The record
  stands in the deployment's configuration (``staffing_pools``)
  or in a file the command names. A record that cannot be read,
  or a declaration missing a field the comparison needs, is a
  named defect that refuses the evaluation — a signal that
  cannot read its record does not guess about it.
- **The open set** is folded from the signaling journal, open
  lifecycles only — a finished or departed worker does not
  count. A worker pool folds ``worker.started`` /
  ``worker.finished`` / ``worker.departed`` by worker id, to the pool
  whose desk the started event's ``sub_contact`` names. A gpu
  pool folds ``gpu.job_started`` / ``gpu.job_finished`` /
  ``gpu.job_failed`` by the job id the events carry in their
  refs, attributed the same way. A journal read carrying dead
  letters refuses the evaluation: a torn lifecycle read could
  cause a false gap.
- **The read-only class** (issue #1453) is the Author's
  standing policy (2026-12-10: "Update our worker policy so
  readonly workers don't count against the limits") in the
  comparison's own form. A worker whose started event
  carries the read-only standing in its refs — stated by
  the dispatching desk on the started emission, carried
  there by the runtime adapter from the worker record —
  stands in the pool's open set as a read-only member:
  present in the fold and named in the reading, and
  excluded from the counted set the order is judged
  against. It draws neither its desk's allowance nor the
  shared pool. The class is a worker-lifecycle form: a gpu
  pool's members are queue jobs, and read-only standing
  changes nothing in the queue's order. Fix work dispatched
  from a read-only worker's findings is a separate, counted
  dispatch — its own started event carries no such standing,
  and the exemption does not leak into it.
- **The buildable set** is read from the pool's boards in the
  boards' own staging terms: an issue that is open, carries
  none of the wait labels (``WAIT_LABELS`` — blocked,
  needs-design-decision, awaiting-verdict, waiting-external)
  and none of the posture labels (``POSTURE_LABELS`` —
  audit, blind: commissioned-form work, an Audit
  investigation or a quarantined run, whose seats are
  commissioned by their own acts and never drawn from a
  pool), and stands unclaimed. Claimed is the board's own grammar: the
  ``claimed`` label standing, or a live §3 claim in the
  comments — a comment opening ``/claim`` carrying its
  ``Agent:`` line, not ended by a later ``/release`` from the
  same agent. A head an open worker already states (its
  started event's issue ref) is staffed, not buildable-standing-
  unstaffed, and is not named.

The episode and latching terms stand in the
sustained-condition primitive (``sustained.py``, issue
#1045), which this evaluation delegates to: an episode is a
maximal run of evaluations in which the condition stands
continuously, the signal fires once per episode when the
condition has held for the pool's hold, and the episode then
latches until an evaluation finds the condition not standing.
What stands here is this signal's own stated form of them:

- The **condition** stands for a pool when its open set is
  below its order AND at least one buildable head stands
  unstaffed.
- The pool's **hold** defaults to ``DEFAULT_HOLD_SECONDS``
  — ten minutes: a finish→successor handoff completes in
  seconds to minutes, so ten minutes separates a handoff from
  a gap; the caught failure stood for hours. The latch's
  record is the state file the command persists beside the
  journal; losing it re-opens episodes, as the primitive
  states.
- A **firing** appends one journal event (type
  ``staffing.understaffed``, provenance ``derived``, ingress
  ``staffing``) carrying the evidence — the pool, the open
  count, the order, the episode's start, and the named heads —
  and emits the router's signal of the same kind to two
  receivers: the pool's owning desk and the orchestrator role.
  Both directions of the done-proof read back from the journal
  and the boards, never from this signal's own log.

The comparison is the deterministic part. **The staffing
choice stays the desk's judgment** — the signal names the gap
and the heads; it does not dispatch, claim, or staff.
"""
from __future__ import annotations
from .evaluation import (
    PoolReading,  # noqa: F401
    StaffingReport,  # noqa: F401
    evaluate,  # noqa: F401
)
from .pools import (
    DEFAULT_HOLD_SECONDS,  # noqa: F401
    KIND,  # noqa: F401
    Pool,  # noqa: F401
    _norm_ref,  # noqa: F401
    buildable_heads,  # noqa: F401
    issue_claimed,  # noqa: F401
    open_members,  # noqa: F401
    parse_pools,  # noqa: F401
)
