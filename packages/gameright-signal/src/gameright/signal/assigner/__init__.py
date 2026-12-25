"""The shadow assigner (issue #1187): on a landing in a pool,
the assignment the freed seat would take — computed from board
data, recorded in the journal, dispatching nothing.

The commission is the Author's (2026-12-18): "worker finishes,
PR merges, other workers are polled, first open issue in the
chain that isn't currently being touched by an active worker is
handed to a new worker" — GameRight pool first, shadow
assignments first, then live on the evidence. This module is
the shadow: the computation and its record. The live flip is a
second, named act, gated on this record under the terms on
#1187's face, and is the Author's to call.

The stated form — every input is a board read; the module
states no pool, order, or issue of its own:

- **The declaration reading.** The landed issue's §4.2
  successor declaration (``conventions.parse_successor``, read
  per face text — body, then each comment — so a prose mention
  never manufactures a record, the #971 discipline). A
  declaration naming an issue is the chain's next link; a
  declaration naming the pool's standing-order record reads
  the queue's head instead; a declaration naming an action is
  recorded as an action, never guessed into an assignment; an
  explicit ``successor: none`` is a terminal reading; no
  declaration is itself a named reading.
- **The queue reading.** The pool's standing order standing as
  board data: one designated issue on the board whose body
  carries the ordered queue (``parse_standing_order``). The
  reading is the first entry that stands assignable. GR #1325
  extends this record's form desk-wide; GR #1309's successor
  wake reads its head — one form, three readers.
- **Assignability** is the board's own staging judgement, in
  the staffing evaluation's terms: open, unheld (the board's
  claim grammar — the ``claimed`` label or a live §3 claim),
  not stated by an open worker, carrying no wait label
  (``WAIT_LABELS``) and no posture label (``POSTURE_LABELS``
  — audit, blind: commissioned-form work the pool never
  draws), and standing under no open native
  blocker. An issue whose native links could not be read is
  never judged assignable — an unread reading is a bar named
  as unread, never a guessed pass (the board-state
  reconciler's discipline).

Every shadow record carries BOTH readings — the declaration's
candidate and the queue's, each with its bar where one stands —
so the record itself shows which reading carries the pool's
order. That is the evidence the plan leaves the chain question
to (course-correction steps 19–20): the native/declaration
reading and the recorded-order reading, graded against the
desk's actual fills, landing by landing. The headline
assignment is the declaration's where it stands, else the
queue's, else none — with the reason named, never a guess:
what the assigner cannot assign it names, as a signal with
the reason (the issue's own bound).

The comparison is the record's second half. When the desk's
next dispatch for the pool stands in the journal (the next
``worker.started`` naming an issue), the shadow's reading is
graded against it: agreement, or a divergence named by class
— the desk chose differently (both issues named), the desk
dispatched nothing inside the window (the refill failure's
own class), or the shadow could not assign where the desk
could (the data's gap, subclassed by the shadow's stated
bar). The window is the caller's stated constant; the first
resolution stands.

Emission is the family's form: one journal event per
computation and per comparison under the kind
``assignment.shadow``, the form carried in refs (``computed``
| ``compared``), provenance ``derived``, ingress ``assigner``,
routed to the owning desk and the orchestrator. An assignment
is a fact about a moment, not a standing condition, so no
episode latch stands here: the episode's identity is the
landing itself, carried in the source key, and the journal's
dedupe makes a re-delivery harmless. The caller's cursor over
the journal is the discipline that answers each landing once
(the staffing runner's mirror cursor, in its standing form).

The weighing this build decided, stated once here as on the
landing record: declarations alone scatter the pool's order
across faces and leave most landings unread (the actuator
case of 2026-12-18 measured zero declarations on ten sampled
faces); a queue record alone severs the chain link from the
faces that carry it, and the §4.2 declaration — the finish
gate's own input — would stand unused. The composed form
costs two reads and a record to keep current; what would
change the choice is the shadow's own evidence — a run where
one reading agrees with the desk and the other diverges
systematically retires the diverging half.
"""
from __future__ import annotations
from .readings import (
    FORM_COMPARED,  # noqa: F401
    FORM_COMPUTED,  # noqa: F401
    INGRESS,  # noqa: F401
    KIND,  # noqa: F401
    PoolIssue,  # noqa: F401
    Reading,  # noqa: F401
    VERDICT_AGREEMENT,  # noqa: F401
    VERDICT_DESK_CHOSE_DIFFERENTLY,  # noqa: F401
    VERDICT_DESK_DISPATCHED_NOTHING,  # noqa: F401
    VERDICT_SHADOW_COULD_NOT_ASSIGN,  # noqa: F401
    bar_for,  # noqa: F401
    parse_standing_order,  # noqa: F401
    read_declaration,  # noqa: F401
)
from .shadow import (
    Comparison,  # noqa: F401
    ShadowRecord,  # noqa: F401
    compare_dispatch,  # noqa: F401
    compared_event,  # noqa: F401
    compute_shadow,  # noqa: F401
    computed_event,  # noqa: F401
)
