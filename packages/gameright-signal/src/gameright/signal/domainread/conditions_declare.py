from __future__ import annotations
from dataclasses import dataclass
from datetime import timedelta


#: The postures a condition branch can carry
#: (GR #2207's ledger, entry 11): **fired** — the
#: reconciler's pass carries each standing instance
#: to main through the wake fabric; **corrected** —
#: the pass answers the pictured standing with a
#: correction of its own, in its own transaction;
#: **pictured** — the branch stands in the view
#: alone, and its consumer is a reader. A kind
#: carries exactly one posture, stated once, on
#: its branch's declaration in its own module;
#: every set the house keeps by kind — the view's
#: composition, the firing set, the escalation
#: set — composes from the declarations at load
#: (GR #2356), so no kind-keyed list stands
#: anywhere to be forgotten or collided on.
FIRED = "fired"
CORRECTED = "corrected"
PICTURED = "pictured"
POSTURES = (FIRED, CORRECTED, PICTURED)


@dataclass(frozen=True)
class Branch:
    """One condition branch's declaration: the kind
    it pictures, its SQL (one SELECT arm per kind's
    leg, joined where a kind stands on two legs),
    the posture it carries, and — for a fired kind
    whose stop escalates to the Author (GR #2254) —
    the lead-in its escalation waits: the span the
    condition already waits inside its since before
    it pictures, past which the standing hour runs.
    Zero where the since is the stop itself; None
    where the kind does not escalate."""

    kind: str
    sql: str
    posture: str
    escalate_lead: timedelta | None = None
