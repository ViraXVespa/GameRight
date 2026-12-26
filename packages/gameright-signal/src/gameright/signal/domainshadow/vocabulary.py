from __future__ import annotations
from dataclasses import dataclass


#: The standing experiment S1 names: the standing draw
#: itself, as the control — the machinery proves
#: itself against behaviour that already runs live
#: before any new behaviour is shadowed (the design
#: record, §6).
EXPERIMENT_STANDING_DRAW = "standing-draw"


#: The leg the computation stands on where the act
#: refused by name (a worker the table does not hold,
#: or one standing finished): the act's refusal is its
#: own form of standing on a leg, and the consumer's
#: own draw in the same cycle refuses identically —
#: its unfilled row carries the refusal's words.
LEG_REFUSED = "refused"


#: The second experiment the machinery names (GR
#: #1187, slice S2 under GR #1925): the chain reading
#: — the landed issue's successor declaration drawn as
#: a loose card, in shadow, to its flip-or-retire act
#: on the evidence. Its run and its verdict stand on
#: GR #1927's face.
EXPERIMENT_CHAIN_READING = "chain-reading"


#: The pick form a loose-card draw records: the pick
#: the chain reading makes — one card, drawn by the
#: loose-card draw narrowed to it — against the
#: grouping form's whole-grouping pick. The grading
#: reads the form and compares in its terms.
PICK_FORM_LOOSE_CARD = "loose-card"


#: The chain reading's declaration forms, as the
#: reading meets them on the landed issue's face: an
#: issue named, to be drawn; an explicit terminal,
#: which names no successor; and everything else that
#: is not an issue naming for this occasion — no
#: record standing, a declaration naming another
#: occasion's trigger, a standing-order naming (the
#: queue record stands superseded as a draw input by
#: the Author's 2026-12-22 revision; the grouping
#: draw is its standing form), or an action naming.
#: Only the first form draws; the rest fall back to
#: the grouping draw's computation, as the design
#: record's S2 terms state.
_DECL_ISSUE = "issue"


_DECL_TERMINAL = "terminal"


_DECL_OTHER = "other"


#: The grading classes (the design record, §3),
#: re-grounded from the 2019 form.
GRADE_AGREEMENT = "agreement"


GRADE_CHOSE_DIFFERENTLY = "chose-differently"


GRADE_SHADOW_UNFILLED = "shadow-unfilled"


GRADE_ACTUAL_OVER_LEG = "actual-over-leg"


GRADE_STALE_FACE = "stale-face"


GRADES: tuple[str, ...] = (
    GRADE_AGREEMENT,
    GRADE_CHOSE_DIFFERENTLY,
    GRADE_SHADOW_UNFILLED,
    GRADE_ACTUAL_OVER_LEG,
    GRADE_STALE_FACE,
)


@dataclass(frozen=True)
class ShadowComputation:
    """One shadow computation's account, as the record
    states it: the grouping the staged read found (its
    issue id, where one stood), and exactly one of the
    pick and the leg — the would-be seating's members,
    or the leg in the act's own vocabulary with the
    member it names."""

    grouping_issue_id: int | None
    pick: dict | None
    leg: str | None
    member_issue_id: int | None


@dataclass(frozen=True)
class ActualOutcome:
    """The outcome a computation is graded against: a
    seating that stands (its grouping, its members,
    its Jobs, its seat), or an unfilled outcome (its
    grouping where one was named) — in either case
    carrying the outcome's own words, so a divergence
    the grading records stands explained beside its
    class."""

    seated: bool
    grouping_issue_id: int | None
    member_issue_ids: tuple
    job_ids: tuple
    seat_worker_id: int | None
    words: str
