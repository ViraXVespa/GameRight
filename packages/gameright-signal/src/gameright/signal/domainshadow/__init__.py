"""The shadow discipline on the domain layer (GR #1187,
slice S1 under GR #1925): a named draw behaviour's
would-be seating, computed in its real form and
recorded, dispatching nothing.

The design of record is GR #1187's design record (on
its face, 2026-12-23). Its settled ground, re-stated
here as this module's charter:

- **No new caller, no new seating path.** The
  standing draw (GR #1766's act, GR #1826's grouping
  form) seats as it stands. What this build adds is a
  mode of the refill consumer and a read of its
  record: at every finish the consumer answers, it
  additionally computes the would-be seating of the
  experiment the record names as standing — one
  experiment at a time — and records it.
- **The computation runs the behaviour in its real
  form** — the draw's own in-transaction acts
  (:func:`domainassign.assign_grouping_in` over the
  staged read) — under a savepoint the cycle **always
  rolls back**. The computation reads the standing
  state the real draw would read at that moment, so
  its pick is the pick the behaviour would take, not
  a model's estimate of it. The rolled-back savepoint
  is the guarantee's mechanism: no claim pair
  stamped, no worktree or gate entry taken, no Job
  opened, no worker's standing moved, no grouping
  consumed, and no delivery a desk could mistake for
  an outcome. The shadow row is the computation's
  only standing write.
- **The consumer's own judgments stand outside the
  acts.** Readiness and the reserve are the refill
  consumer's reads, not the draw's; the computation
  does not re-judge them. Where they hold the real
  seating back, the record shows the shadow's pick
  against the outcome's own words — a divergence
  whose cause the record names, which is what the
  record is for.
- **The record** is the schema's ``assignment_shadow``
  table: one row per computation — the occasioning
  finish, the experiment's name, the would-be seating
  (the grouping, its members, their trees, the gate)
  or the leg it stood on in the act's own vocabulary
  with the member it names — and the row's second
  half, the grading, when it lands.
- **The grading** reads the shadow's pick against the
  next seating that stands for that desk — the
  refill's own outcome in the computation's cycle, or
  a seating standing in ``work_records`` — the first
  resolution standing. The classes, re-grounded from
  the 2019 form the design record names:
  ``agreement``; ``chose-differently`` (both picks
  named); ``shadow-unfilled`` (the shadow assigned,
  the actual filled nothing in its cycle — the
  refill failure's class); ``actual-over-leg`` (the
  actual assigned, the shadow stood on a leg — the
  data's gap, its detail naming the leg); and
  ``stale-face`` (a pick the interval's seatings took
  from under the shadow — a member of its pick stands
  claimed by a seating other than the one graded
  against).

The read surface stands in this module too:
:func:`read_record` composes the assignment record —
the refill outcomes (the outbox's ``seat.refilled``
and ``seat.unfilled`` rows) and the shadow record
together — for the ``signal assignment-record``
command and its MCP op (GR #1191's gap 3: read-class,
no exception entry).

The chain reading (S2, GR #1927) stands here too,
as the machinery's second named experiment — never
as the consumer's standing one. Its computation
(:func:`compute_chain_shadow`) reads the landed
issue's successor declaration in the standing
grammar (``assigner.read_declaration`` over the
face the corpus carries — the body; this layer
holds no comments store, and the reading states
that bound by reading what stands): where the
declaration names an issue for the finish's
occasion, the shadow draws that card loose through
the loose-card draw narrowed to it, and the pick
records its form; where no issue naming stands —
no record, a terminal, another occasion's trigger,
a standing-order naming (the queue record stands
superseded as a draw input by the Author's
2026-12-22 revision, the grouping draw its standing
form), an action — the computation is the grouping
draw's own, as the design record's S2 terms state.
Its grading compares a loose-card pick in its own
terms inside the standing five classes. The
experiment's run and its flip-or-retire verdict
stand on GR #1927's face; GR #1558's composition
authors after this landing, as the design record
names. The connection is the caller's, on the
flagship's terms.
"""
from __future__ import annotations
from .chain import (
    compute_and_record_chain,  # noqa: F401
    compute_chain_shadow,  # noqa: F401
)
from .grading import grade_row  # noqa: F401
from .outcomes import (
    grade_cycle_outcome,  # noqa: F401
    grade_standing_against_record,  # noqa: F401
    read_record,  # noqa: F401
)
from .standing_draw import (
    compute_and_record,  # noqa: F401
    compute_shadow,  # noqa: F401
    record_computation,  # noqa: F401
)
from .vocabulary import (
    ActualOutcome,  # noqa: F401
    EXPERIMENT_CHAIN_READING,  # noqa: F401
    EXPERIMENT_STANDING_DRAW,  # noqa: F401
    GRADES,  # noqa: F401
    GRADE_ACTUAL_OVER_LEG,  # noqa: F401
    GRADE_AGREEMENT,  # noqa: F401
    GRADE_CHOSE_DIFFERENTLY,  # noqa: F401
    GRADE_SHADOW_UNFILLED,  # noqa: F401
    GRADE_STALE_FACE,  # noqa: F401
    LEG_REFUSED,  # noqa: F401
    PICK_FORM_LOOSE_CARD,  # noqa: F401
    ShadowComputation,  # noqa: F401
)
