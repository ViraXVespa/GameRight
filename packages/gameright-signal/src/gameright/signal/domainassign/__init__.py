"""Claiming and assignment (GR #1766): the assignment
act of the settled SQL design, as one atomic call
against the domain schema (GR #1764).

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper). Its prod named
what the draft had left unwritten — verbatim: "did you
think about how a worker gets assigned an issue? Like...
How it should be a simple, automatic call against the
db...?" This module is that call. Her seating direction
governs its standing (verbatim, 2026-12-21): "It should
be self seating for remote agent surfaces, with
assignment managed by the issues board and proper
triaging." A surface seats itself by invoking the act
against its own connection; no desk-side seating
procedure stands between the worker and the call, and
no CLI command stands over it — the design names a call
against the database, and the callable is the surface.

The act, :func:`assign_next`, is one transaction:

- **The desk is locked, then read.** The seating
  worker's desk is the root of its parentage chain (a
  desk is the workers table's root row; there is no
  desks table). The act locks the root's row for the
  transaction, so seatings under one desk serialize on
  it and the limits the act reads are the limits that
  stand when it commits; seatings under different desks
  proceed in parallel.
- **Choosing and claiming are one statement.** A single
  UPDATE selects the next issue standing ``can_claim``
  for the worker's desk and door — the ``issue_claim``
  view's derivation, narrowed by the assignments table
  to this desk's relation: an entry naming the desk's
  root, the issue's repository (or standing unbound),
  and the asked door (or standing unscoped), whose
  seat cap the desk's live holds have not reached —
  and stamps ``claimed_by`` / ``claimed_at`` on that
  row in the same statement, ``FOR UPDATE SKIP LOCKED``
  on the pick, ``claimed_by IS NULL`` on the take, so
  a take against a live hold changes zero rows and two
  seatings can never take the same issue. The claim
  pair's movement closes the issue's prior version
  into its history twin, in the same transaction, by
  the schema's own trigger: past holders are the
  twin's record, and there is no claims table.
- **The worktree is taken in the same transaction.**
  The next ``prepped`` entry in ``worktree_queue`` for
  the claimed issue's repository, taken by the queue
  form (``UPDATE … WHERE state = 'prepped' …
  FOR UPDATE SKIP LOCKED … RETURNING``). An entry
  stands in that queue only once its preparation is
  done — assignment sends the worker to a prepped
  worktree; it does not seat the worker and then
  prepare one (the Author's direction, GR #1760). No
  takeable worktree standing, no issue taken: the acts
  stand or fall together, as the transaction they are.
- **The gate is taken in the same transaction.** When
  the seating names a resource queue, the next
  ``queued`` entry standing for it (an entry naming
  this worker, or naming none) is taken in the queue
  form and stands ``started`` — and no standing entry
  means no seating, on the same stand-or-fall terms.
- **The Job opens in the same transaction.** The
  ``work_records`` row — the worker's unit of work,
  where the name Job belongs — carrying the desk and
  door as they stood (the desk named by the assignments
  entry that admitted the claim), the resource_queue
  entry that gated the claim and the worktree_queue
  entry it was sent to as its foreign keys; the tree's
  row names the Job back. Choosing, claiming, the
  worktree, the gate, and the work record are one
  atomic act: no separate claim step, no second store
  to consult, no window where two seatings take the
  same issue, and no seat idling while its tree is
  made ready.

The act also stands in the caller's transaction —
:func:`assign_next_in`, the same statements committing
nothing — for the one caller whose work must stand or
fall with the seating it triggers: the seat-refill
loop (GR #1826), whose consumer calls the act at a
worker's finish and records the outcome in the same
transaction. In that form the act returns its account
of itself (a :class:`Seating`): the seating, or the
leg it stood on — no claimable work admitted, the
desk's holds at the admitting entry's cap, the staged
head's preparation incomplete, no gate entry standing
— with the head's facts where a leg names them, so
the caller records why no seating stands instead of
deriving a second take of its own.

**The refill's draw is a grouping** (the Author's
settlement of 2026-12-22, 16:24 CST: "Autoassignment
fix and prepared grouping assignments as part triage
plz"; her ruling on the revision, 16:41 CST: "(b)
Revise."). Triage's product is prepared grouping
assignments: the grouping, its order, and its seat
charge, prepared during triage ahead of any seat
freeing. The grouping is authored once, where
triage's record already lives — the board, on the
cards: an umbrella issue whose sub-issues are the
grouping's members, the board's standing family form
— and this layer derives its grouping view from that
record in the chain's standing one-way form, exactly
as it derives the issues themselves (the write side
carries the parentage and the labels; the read
layer's ``standing_groupings`` composes them). Her
question on the desk's first proposal — "(a) You
want two sources of truth, GH and domain?" — refused
a second authoring home: no grouping record is
written in this layer, and the draw reads the
projection of the one truth. :func:`staged_grouping`
is that read standing alone: the next grouping
standing for the seating worker's desk — the first
umbrella, in the record's standing order, whose
members the desk's relation admits whole, with a
member standing open and none standing claimed —
with its readiness read off the grouping's own
record (the umbrella carrying triage's unready
naming, the label ``grouping:unready``, stands
unready; the naming's absence is the prepared
standing — unreadiness is triage's unfinished work,
named at triage, never discovered at the refill) and
the reserve facts the caller judges by (the admitting
entry's cap for the grouping's first open member, the
desk's live holds). :func:`assign_grouping_in` is the
draw in the caller's transaction: the grouping taken
whole — every member standing open claimed in the
record's order, each claim the claim statement's own
form narrowed to the member, a takeable worktree drawn
per member, the named gate taken once for the seating
and carried on its first Job, a Job opened per member
— the members' acts standing or falling together, as
the act's own form stands: a grouping is never seated
in part. Its account is a :class:`GroupingSeating`:
the seatings, or the leg it stood on with the member
it names. :func:`assign_next` stands as it stood —
the named act for a caller seating a worker on the
one card the act picks; autoassignment's draw, the
refill's, is the grouping form above.

The resource queue's take also stands as its own
act — :func:`take_resource_entry`, the same UPDATE
form, its own transaction — for the callers whose
work is the take alone. The worktree take stands
only inside the assignment acts (GR #2252): a
dispatch-born row's draw is its Job's link, which
only an act that opens the Job can write, so no
bare take stands beside them.

What stands here is the acts and their proofs only:
no writer fills these tables (the write side is
GR #1765), no reader composes them (the read layer is
GR #1767), and nothing here touches a live deployment.
The connection is the caller's, on the flagship's
terms, as the schema's own module stands. The draft's
four open questions stand open; this build settles
none of them.
"""
from __future__ import annotations
from .grouping import (
    assign_grouping_in,  # noqa: F401
    staged_grouping,  # noqa: F401
)
from .next import (
    assign_next,  # noqa: F401
    assign_next_in,  # noqa: F401
)
from .record import (
    AssignmentRecordError,  # noqa: F401
    DeskAssignment,  # noqa: F401
    carry_in,  # noqa: F401
    desks_for,  # noqa: F401
    reconcile_in,  # noqa: F401
    record_for,  # noqa: F401
)
from .enrolment import (
    DeskLink,  # noqa: F401
    EnrolmentDeclaration,  # noqa: F401
    carry_enrolment,  # noqa: F401
    enrolment_for,  # noqa: F401
    reconcile_desks,  # noqa: F401
)
from .takes import (
    take_resource_entry,  # noqa: F401
)
from .vocabulary import (
    Assignment,  # noqa: F401
    AssignmentRefusal,  # noqa: F401
    GROUPING_UNREADY_LABEL,  # noqa: F401
    GroupingHead,  # noqa: F401
    GroupingMember,  # noqa: F401
    GroupingSeating,  # noqa: F401
    LEG_AT_CAP,  # noqa: F401
    LEG_CONTENDED,  # noqa: F401
    LEG_GATE_EMPTY,  # noqa: F401
    LEG_HEAD_UNPREPARED,  # noqa: F401
    LEG_MEMBER_STANDING,  # noqa: F401
    LEG_NO_WORK,  # noqa: F401
    Seating,  # noqa: F401
)
