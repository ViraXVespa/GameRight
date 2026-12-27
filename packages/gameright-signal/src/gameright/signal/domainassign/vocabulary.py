from __future__ import annotations
from dataclasses import dataclass


class AssignmentRefusal(RuntimeError):
    """A seating that cannot stand, in plain words: a
    worker the table does not hold, or one whose
    standing is finished. A seating that merely finds
    no work standing for it is not a refusal — the act
    returns None, as a queue's take does."""


#: The legs the act can stand on when no seating
#: stands, as its account names them (GR #1826). A leg
#: is a fact about the standing state the act read, in
#: the order the act meets it: the pick found no
#: claimable work the desk's relation admits; the pick
#: found work but every admitting entry's seat cap
#: stands reached by the desk's live holds; the pick
#: stood but a concurrent take held its row (the claim
#: skips a locked row rather than wait); the claim
#: stood but the staged head's preparation is
#: incomplete (no takeable worktree stands for its
#: repository — neither pool stock nor a dispatch-bound
#: row; the act fills nothing past the head);
#: the claim and the tree stood but no entry stands
#: queued in the named gate.
LEG_NO_WORK = "no-work"


LEG_AT_CAP = "at-cap"


LEG_CONTENDED = "contended"


LEG_HEAD_UNPREPARED = "head-unprepared"


LEG_GATE_EMPTY = "gate-empty"


#: The grouping draw's own leg (GR #1826, the revised
#: draw): a member of the grouping no longer stands
#: claimable in its own right — it stands blocked, or
#: its standing moved between the staged read and the
#: take. The grouping seats whole or not at all, so
#: the member's standing is the take's refusal, named
#: with the member.
LEG_MEMBER_STANDING = "member-standing"


#: Triage's unready naming, carried on a grouping's
#: umbrella on the board and derived with its labels:
#: a grouping whose umbrella carries it stands
#: unready — its preparation is triage's unfinished
#: work, named at triage on the grouping's own record
#: — and its absence is the prepared standing. The
#: read layer's standing_groupings view derives the
#: same word.
GROUPING_UNREADY_LABEL = "grouping:unready"


@dataclass(frozen=True)
class Seating:
    """The assignment act's account of one calling
    (GR #1826): the seating it opened, or the leg it
    stood on and the staged head's facts where the leg
    names them. Exactly one of ``assignment`` and
    ``leg`` stands."""

    assignment: Assignment | None
    leg: str | None
    head_issue_id: int | None
    head_issue_number: int | None
    head_repository_id: int | None


@dataclass(frozen=True)
class GroupingMember:
    """One member of a grouping, as the staged read
    found it: the issue, its repository, and its
    standing in the record — open or closed, the
    blocker where one stands, and whether the claim
    derivation stands it claimable."""

    issue_id: int
    issue_number: int
    repository_id: int
    state: str
    blocked_by: int | None
    can_claim: bool


@dataclass(frozen=True)
class GroupingHead:
    """The grouping the draw would take for a desk,
    read without taking (GR #1826): the umbrella (the
    grouping's own record on the board), its members in
    the record's order, its readiness read off the
    umbrella's record, the entry that would admit its
    first open member (its name and its seat cap — None
    where no cap stands), and the desk tree's live
    claim holds as the claim statement counts them."""

    umbrella_id: int
    umbrella_number: int
    umbrella_repository_id: int
    ready: bool
    members: tuple
    desk: str
    seat_cap: int | None
    holds: int

    @property
    def open_members(self) -> tuple:
        """The members standing open — the cards the
        take would claim. A member standing closed is
        work already done; the take names the grouping
        whole by its open remainder, and seats that."""
        return tuple(m for m in self.members if m.state == "open")


@dataclass(frozen=True)
class GroupingSeating:
    """The grouping draw's account of one calling
    (GR #1826): the seatings it opened — one
    :class:`Assignment` per member taken, in the
    record's order — or the leg it stood on and the
    member the leg names. Exactly one of
    ``assignments`` and ``leg`` stands non-empty."""

    assignments: tuple
    leg: str | None
    member_issue_id: int | None
    member_issue_number: int | None
    member_repository_id: int | None


@dataclass(frozen=True)
class Assignment:
    """One seating, as the act opened it: the issue
    claimed, the Job's row, and the two queue entries
    the Job carries — the gate that admitted the claim
    and the worktree the worker was sent to."""

    job_id: int
    issue_id: int
    repository_id: int
    issue_number: int
    worker_id: int
    desk: str
    door: str
    worktree_queue_id: int
    worktree_name: str
    worktree_path: str
    resource_queue_id: int | None
    claimed_at: object
