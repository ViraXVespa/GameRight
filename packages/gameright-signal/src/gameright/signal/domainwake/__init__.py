"""The orchestrator's wake surface (GR #1855): the
rows are the record, the NOTIFY is the wake.

The Author's question (2026-12-22): "And how would
you do that if nothing wakes you for a read when
something changes?" Main's job is orchestration via
triage, and the cure is the design's own principle
applied to its orchestrator — the writes themselves
wake main, through the chain's NOTIFY fabric, with
no timed poll added anywhere. The correction on the
card's face governs the form: the wake rows were
never the wake. They are the record — the
disposition ledger each wake ends in, acted or named
as no-act. **The wake is the NOTIFY**, on this
module's channel (:data:`WAKE_CHANNEL`), fired by
the occasioning write inside its own transaction —
delivered at commit, never before — and main's
consumption of it is a listener, not a detector: a
standing subscription that hands the event to main
on its arrival, the shape the relay (GR #1821)
already proves.

**The classes** — one row per event of the classes
the surface carries, each row carrying what its
consumer needs to act without a second read (the
card or PR, the surface that entered it, the
instant it landed). **The routing (GR #2184):**
the surface stood as the orchestrator's by
construction, every class inheriting main as its
consumer; the routing re-derivation (the ledger
on GR #2165) keyed each class to the act it
occasions, and the read surface now derives each
row's consumer from the facts the row carries —
the owning desk of its subject, in the router's
standing derivation — with the Author's surface
keeping the exception forms (GR #2256), their
consumer the repository owner: a genuinely
outside opening, a flag stop, a cross-desk
blocked-by. Two classes stand retired as records
(below).

- ``blocker-card`` — a card whose Priority field
  newly stands at high or critical on its field
  record (GR #3187; the label form's pair, carried
  onto the field), or a native
  blocked-by entered against standing work. Signal
  lost is priority:high by the standing rule, so
  this class carries it. Written by the GitHub
  ingress (``domainwrite``).
- ``outside-pr`` — a pull request opened by an
  out-of-house worker, judged by the ingress from
  the delivery's facts together — the author beside
  the branch (GR #2184), where the old form read
  the branch alone: an opening from another
  repository, from an outside surface's branch
  namespace (the Grok surfaces of record), or by
  an author who is not the deployment's declared
  principal is an outside surface's work, whose
  observation starts at its entry; the principal's
  own openings from the house's branch forms are
  the house's own work and land no row. Its
  consumer is the repository owner, its act the
  observation. Written by the GitHub ingress.
- ``worker-stopped`` — a worker standing stopped:
  a relay entry standing unanswered (written by
  the relay's ask, ``domainrelay``), a worker
  standing died (written by both writes that land
  the died standing — the launcher's terminal write
  and a surface's reported death, ``domainwrite``),
  a seat stopped on a flag (the flag stop's write).
  The classes whose cost compounds in silence.
- ``seat-unrefilled`` — **retired as a wake class
  (GR #2184).** Its rows were a finish whose seat
  stood unrefilled, written by the refill loop's
  own outcome act (``domainconsume``, GR #1826);
  GR #1855's founding clause retired the class
  into the loop's own record once the loop closed
  the course, and the loop stands closed — the
  unfilled outcome's record is the loop's
  deliveries row, where its readers read it, and
  no wake row stands on an outcome from the
  retirement. Rows standing from before it derive
  the consumer ``record`` on the read surface.
- ``grouping-discharged`` — a staged grouping's
  blocked-by discharged (GR #1890): a write that
  closes the card a grouping's member stands
  blocked by, or removes the relation outright,
  lands its row in that write's own transaction,
  naming the grouping by its umbrella (the row's
  issue) and the discharged relation in its refs.
  The class's consumer is the draw itself: the
  refill loop's next occasion at the grouping's
  desk reads the row and disposes it against that
  read's outcome — seated, or standing with its
  reason — through the in-transaction disposition
  form (:func:`dispose_wake_in`). A discharge with
  no staged grouping behind it lands no row.
- ``divergence`` — a divergence opening in an
  area, or at a stated job's step grain (GR #3146):
  the divergence derivation's newly standing
  instance, routed by the serve's divergence cycle
  to the desk the routes join derives, its row
  keyed on the instance (the area or the job and
  step, the divergence's kind, and the moment it
  opened as the derivation states it) — a standing
  instance routes once, a closed-and-reopened one
  afresh. The row is the routing's delivery record;
  currency is never read from it — the derivation
  is re-read at the asking. At area grain the row
  carries no object; at step grain, its worker.
- ``principal-comment`` — a comment landing by the
  deployment's declared principal (GR #2138): the
  one comment class the design carries as
  first-class (the journal design's §5 #19 named it
  beside ``comment.created`` itself). The row is a
  record of the landing, never state — this layer
  holds no comments table; its disposition class
  is the comment card's owning desk (GR #2184),
  main keeping only comments on cards main owns,
  whose act is carrying the ruling — and a card
  that stands closed ends it on the observation,
  no act on it remaining (GR #2179). A redelivered
  creation finds its row standing, judged on the
  comment's own id, and lands no second. Written by
  the GitHub ingress.
- ``claim-refused`` — a claim judgment refused
  (GR #2138), **retired as a wake class
  (GR #2184)**: a take against another's live hold,
  a release by a non-holder, a take naming no
  holder. The attempt stands in the record as the
  attempt it was (GR #1729's form), naming the
  would-be holder, the standing holder where one
  stands, and the judgment; a successful movement
  writes no row — the receipts rule's shape, only
  the failure leaves a record. The record is
  written as a record: no wake notice fires on it,
  it carries no routing, and it stands in no
  disposal queue — the attempting seat knows its
  refusal in its own act, and the record's readers
  are the claims census and the audit. Written by
  the GitHub ingress.

**The listener, and its last hop, named.** This
module stands the listener's form
(:class:`WakeListener`): a standing LISTEN on the
wake channel that hands each arrival's row to its
caller, the PresentationRefresher's sibling shape.
The last hop into main's chat is an arrival, not a
cadence, and it stands in the house's own
event-hook form: a hook process standing on the
listener, whose write on an event is what fires
main's attention — the boot-recovery hook is the
standing specimen of an event waking a chat in this
house. Standing that hook over this listener is
main's side of the act, sequenced on this card's
landing as the card states; this build stands the
channel, the rows, and the listener form it hangs
on, and names the hop here rather than letting a
periodic check stand in for it.

**Disposition.** A row ends by its disposition —
acted, or named as no-act with the reason — written
through :func:`dispose_wake` in its own transaction.
A wake that fires and vanishes unrecorded is the
silent-stop defect in a new coat: the row stands
open until its disposition lands, and the read
layer's panel (``standing_wake_entries``) carries
it standing.

Beside the consuming acts, a row ends on its
**observed ground** (GR #2179): the disposal
consumer (``domainconsume``) re-reads the standing
pile each cycle, and a row whose ground the layer
observes as passed — the act it summoned can no
longer be taken on its subject: its card closed,
its pull request merged, its worker finished —
ends **no-act, the passed ground as its stated
reason**. The key is the observation, not a
consumer's next cycle: grounds pass through writes
that fire no wake, and a pile that waits for acts
grows past the disposal that stands. Rows whose
grounds still stand wait for their consumer's act
as before; the ``principal-comment`` class carries
the one narrow ground (its card closed) and
otherwise waits for main's hand, the layer holding
no observation of a comment's consumption. Two
classes are outside the disposal entirely
(GR #2165's routing re-derivation): ``seat-
unrefilled`` and ``claim-refused`` retire as wake
classes — their rows leave the pile by the route
change, not by disposal.
"""
from __future__ import annotations
from .disposition import (
    WakeListener,  # noqa: F401
    dispose_wake,  # noqa: F401
    dispose_wake_in,  # noqa: F401
    wake_entry,  # noqa: F401
)
from .records import (
    DISPOSITIONS,  # noqa: F401
    KINDS,  # noqa: F401
    KIND_BLOCKER_CARD,  # noqa: F401
    KIND_CLAIM_REFUSED,  # noqa: F401
    KIND_DIVERGENCE,  # noqa: F401
    KIND_GROUPING_DISCHARGED,  # noqa: F401
    KIND_OUTSIDE_PR,  # noqa: F401
    KIND_PRINCIPAL_COMMENT,  # noqa: F401
    KIND_SEAT_UNREFILLED,  # noqa: F401
    KIND_STANDING_CONDITION,  # noqa: F401
    KIND_WORKER_STOPPED,  # noqa: F401
    OUTSIDE_BRANCH_NAMESPACES,  # noqa: F401
    PRIORITY_FIELD,  # noqa: F401
    PRIORITY_VALUES,  # noqa: F401
    WAKE_CHANNEL,  # noqa: F401
    WakeRefusal,  # noqa: F401
    record_wake,  # noqa: F401
    wake_payload,  # noqa: F401
)


__all__ = [
    "WAKE_CHANNEL",
    "KIND_BLOCKER_CARD",
    "KIND_OUTSIDE_PR",
    "KIND_WORKER_STOPPED",
    "KIND_SEAT_UNREFILLED",
    "KIND_GROUPING_DISCHARGED",
    "KIND_DIVERGENCE",
    "KIND_PRINCIPAL_COMMENT",
    "KIND_CLAIM_REFUSED",
    "OUTSIDE_BRANCH_NAMESPACES",
    "KINDS",
    "DISPOSITIONS",
    "WakeRefusal",
    "WakeListener",
    "wake_payload",
    "record_wake",
    "dispose_wake",
    "dispose_wake_in",
    "wake_entry",
]
