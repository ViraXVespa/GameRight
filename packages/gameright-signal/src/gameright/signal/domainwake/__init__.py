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
main's job turns on, each row carrying what main
needs to act without a second read (the card or PR,
the surface that entered it, the instant it landed):

- ``blocker-card`` — a card entered carrying the
  board's priority vocabulary (``priority:high``,
  and ``priority:critical`` standing beside it in
  the layer's own vocabulary), or a native
  blocked-by entered against standing work. Signal
  lost is priority:high by the standing rule, so
  this class carries it. Written by the GitHub
  ingress (``domainwrite``).
- ``outside-pr`` — a pull request opened by an
  out-of-house worker, judged by the ingress from
  the delivery's own facts: the house's seats open
  from ``seat/`` branches in the base repository,
  and an opening standing outside that form is an
  outside surface's work, whose observation starts
  at its entry. Written by the GitHub ingress.
- ``worker-stopped`` — a worker standing stopped:
  a relay entry standing unanswered (written by
  the relay's ask, ``domainrelay``), a worker
  standing died (written by both writes that land
  the died standing — the launcher's terminal write
  and a surface's reported death, ``domainwrite``),
  a seat stopped on a flag (the flag stop's write).
  The classes whose cost compounds in silence.
- ``seat-unrefilled`` — a finish whose seat stands
  unrefilled, written by the refill loop's own
  outcome act (``domainconsume``, GR #1826) in the
  transaction that records its ``seat.unfilled``
  outcome. The class stands in its composed form,
  as the card states: the loop has closed the
  course, so its rows are the loop's unfilled
  outcomes announced to main — no second detector
  stands beside the loop, and a filled seat writes
  no row.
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
- ``principal-comment`` — a comment landing by the
  deployment's declared principal (GR #2138): the
  one comment class the design carries as
  first-class (the journal design's §5 #19 named it
  beside ``comment.created`` itself). The row is a
  record of the landing, never state — this layer
  holds no comments table and the row derives no
  routing; its disposition on an open card is
  main's, as the blocker and outside classes are —
  and a card that stands closed ends it on the
  observation, no act on it remaining (GR #2179).
  A redelivered
  creation finds its row standing, judged on the
  comment's own id, and lands no second. Written by
  the GitHub ingress.
- ``claim-refused`` — a claim judgment refused
  (GR #2138): a take against another's live hold, a
  release by a non-holder, a take naming no holder.
  The attempt stands in the record as the attempt
  it was (GR #1729's form), naming the would-be
  holder, the standing holder where one stands, and
  the judgment; a successful movement writes no
  row — the receipts rule's shape, only the failure
  leaves a record. Its reader is the desk that must
  act on the refusal. Written by the GitHub ingress.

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
    KIND_GROUPING_DISCHARGED,  # noqa: F401
    KIND_OUTSIDE_PR,  # noqa: F401
    KIND_PRINCIPAL_COMMENT,  # noqa: F401
    KIND_SEAT_UNREFILLED,  # noqa: F401
    KIND_STANDING_CONDITION,  # noqa: F401
    KIND_WORKER_STOPPED,  # noqa: F401
    PRIORITY_LABELS,  # noqa: F401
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
    "KIND_PRINCIPAL_COMMENT",
    "KIND_CLAIM_REFUSED",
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
