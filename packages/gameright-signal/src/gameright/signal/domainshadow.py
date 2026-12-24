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

import json
import re
from dataclasses import dataclass

from . import assigner, domainassign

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


def compute_shadow(db, seat_worker_id: int, *,
                   door: str | None = None,
                   queue: str | None = None) -> ShadowComputation:
    """Compute one would-be seating: the staged read
    and the draw's own acts, under a savepoint this
    function always rolls back — on a seating, on a
    leg, and on the act's refusal alike. The caller
    records the account (:func:`record_computation`);
    nothing the computation took stands when this
    returns, and no exception of the act's escapes."""
    grouping = domainassign.staged_grouping(
        db, seat_worker_id, door=door)
    if grouping is None:
        return ShadowComputation(
            None, None, domainassign.LEG_NO_WORK, None)
    db.execute("SAVEPOINT shadow_act")
    try:
        seating = domainassign.assign_grouping_in(
            db, seat_worker_id, grouping, door=door, queue=queue)
    except domainassign.AssignmentRefusal:
        db.execute("ROLLBACK TO SAVEPOINT shadow_act")
        db.execute("RELEASE SAVEPOINT shadow_act")
        return ShadowComputation(
            grouping.umbrella_id, None, LEG_REFUSED, None)
    db.execute("ROLLBACK TO SAVEPOINT shadow_act")
    db.execute("RELEASE SAVEPOINT shadow_act")
    if seating.assignments:
        pick = {"members": [
            {
                "issue_id": got.issue_id,
                "issue_number": got.issue_number,
                "repository_id": got.repository_id,
                "worktree_queue_id": got.worktree_queue_id,
                "worktree_name": got.worktree_name,
                "resource_queue_id": got.resource_queue_id,
                "door": got.door,
            }
            for got in seating.assignments
        ]}
        return ShadowComputation(
            grouping.umbrella_id, pick, None, None)
    return ShadowComputation(
        grouping.umbrella_id, None, seating.leg,
        seating.member_issue_id)


def record_computation(db, *, experiment: str, desk: str,
                       freed_worker_id: int, seat_worker_id: int,
                       computation: ShadowComputation) -> int:
    """Land one computation in the shadow record, in
    the caller's transaction: the row the grading's
    second half completes. Returns the row's id."""
    row = db.execute(
        "INSERT INTO assignment_shadow"
        " (experiment, desk, freed_worker_id, seat_worker_id,"
        " grouping_issue_id, member_issue_id, pick, leg)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (experiment, desk, freed_worker_id, seat_worker_id,
         computation.grouping_issue_id,
         computation.member_issue_id,
         json.dumps(computation.pick)
         if computation.pick is not None else None,
         computation.leg),
    ).fetchone()
    return int(row[0])


def compute_and_record(db, *, experiment: str, desk: str,
                       freed_worker_id: int, seat_worker_id: int,
                       door: str | None = None,
                       queue: str | None = None) -> int:
    """The consumer's one call: compute the would-be
    seating and land its record, in the cycle's
    transaction. Returns the shadow row's id."""
    computation = compute_shadow(
        db, seat_worker_id, door=door, queue=queue)
    return record_computation(
        db, experiment=experiment, desk=desk,
        freed_worker_id=freed_worker_id,
        seat_worker_id=seat_worker_id, computation=computation)


# -- the chain reading (S2) --

# A declaration's reference to its successor, in the
# assigner grammar's own shape: an owner/repository
# prefix where the target carries one, then the
# number. The landed issue's own repository is the
# reading's default, as the grammar's readers hold.
_REF_SHAPE = re.compile(
    r"(?:(?P<owner>[A-Za-z0-9_.-]+)/"
    r"(?P<repo>[A-Za-z0-9_.-]+))?#(?P<number>\d+)")


def _landed_issue_id(db, freed_worker_id: int):
    """The issue the freed worker's finish landed:
    its latest finished Job's issue — the consumer's
    own freed-line read, on the Job the finish
    closed."""
    row = db.execute(
        "SELECT issue_id FROM work_records"
        " WHERE worker_id = %s AND finished_at IS NOT NULL"
        " ORDER BY finished_at DESC, id DESC LIMIT 1",
        (freed_worker_id,),
    ).fetchone()
    return int(row[0]) if row and row[0] is not None else None


def _declaration_reading(db, landed_issue_id: int):
    """The chain reading of one landed issue's face,
    in the standing grammar (``assigner.read_declaration``
    over the face the corpus carries — the body; the
    layer holds no comments store, and the reading
    states that bound by reading what stands). Returns
    the form and, where the form names an issue that
    stands in the record, its id — the form alone,
    with no id, where the named issue does not stand."""
    row = db.execute(
        "SELECT body, repository_id FROM issues WHERE id = %s",
        (landed_issue_id,),
    ).fetchone()
    if row is None:
        return _DECL_OTHER, None
    body, repository_id = row
    declaration = assigner.read_declaration([body or ""])
    if declaration is None:
        return _DECL_OTHER, None
    if declaration.terminal:
        return _DECL_TERMINAL, None
    target = (declaration.target or "").strip()
    if not target:
        return _DECL_OTHER, None
    if declaration.trigger and declaration.trigger != "on-finish":
        return _DECL_OTHER, None
    match = _REF_SHAPE.search(target)
    if match is None:
        return _DECL_OTHER, None
    repo_id = repository_id
    if match.group("owner"):
        named = db.execute(
            "SELECT id FROM repositories"
            " WHERE owner = %s AND name = %s",
            (match.group("owner"), match.group("repo")),
        ).fetchone()
        if named is None:
            return _DECL_ISSUE, None
        repo_id = int(named[0])
    found = db.execute(
        "SELECT id FROM issues"
        " WHERE repository_id = %s AND number = %s",
        (repo_id, int(match.group("number"))),
    ).fetchone()
    if found is None:
        return _DECL_ISSUE, None
    return _DECL_ISSUE, int(found[0])


def _parent_of(db, issue_id: int):
    row = db.execute(
        "SELECT parent_id FROM issues WHERE id = %s",
        (issue_id,),
    ).fetchone()
    return int(row[0]) if row and row[0] is not None else None


def compute_chain_shadow(db, seat_worker_id: int, *,
                         freed_worker_id: int,
                         door: str | None = None,
                         queue: str | None = None,
                         landed_issue_id: int | None = None
                         ) -> ShadowComputation:
    """Compute the chain reading's would-be seating
    for one finish (GR #1927): the landed issue's
    successor declaration, read in the standing
    grammar; where it names an issue for this
    occasion, that card drawn loose through the
    loose-card draw narrowed to it
    (:func:`domainassign.assign_next_in` with the card
    named), under the savepoint discipline
    :func:`compute_shadow` holds — always rolled
    back, the record the computation's only standing
    write. Where no issue naming stands for the
    occasion, the computation is the grouping draw's
    own, unchanged. ``landed_issue_id`` names the
    occasion's landed issue where the caller carries
    it; unnamed, the freed worker's latest finished
    Job names it, as the consumer's cycle reads it."""
    if landed_issue_id is None:
        landed_issue_id = _landed_issue_id(db, freed_worker_id)
    form, successor_id = (
        (_DECL_OTHER, None) if landed_issue_id is None
        else _declaration_reading(db, landed_issue_id))
    if form != _DECL_ISSUE:
        return compute_shadow(db, seat_worker_id, door=door, queue=queue)
    if successor_id is None:
        return ShadowComputation(
            None, None, domainassign.LEG_NO_WORK, None)
    parent = _parent_of(db, successor_id)
    db.execute("SAVEPOINT shadow_act")
    try:
        seating = domainassign.assign_next_in(
            db, seat_worker_id, door=door, queue=queue,
            issue_id=successor_id)
    except domainassign.AssignmentRefusal:
        db.execute("ROLLBACK TO SAVEPOINT shadow_act")
        db.execute("RELEASE SAVEPOINT shadow_act")
        return ShadowComputation(
            parent, None, LEG_REFUSED, successor_id)
    db.execute("ROLLBACK TO SAVEPOINT shadow_act")
    db.execute("RELEASE SAVEPOINT shadow_act")
    if seating.assignment is not None:
        got = seating.assignment
        pick = {
            "form": PICK_FORM_LOOSE_CARD,
            "declared_from": landed_issue_id,
            "members": [
                {
                    "issue_id": got.issue_id,
                    "issue_number": got.issue_number,
                    "repository_id": got.repository_id,
                    "worktree_queue_id": got.worktree_queue_id,
                    "worktree_name": got.worktree_name,
                    "resource_queue_id": got.resource_queue_id,
                    "door": got.door,
                }
            ],
        }
        return ShadowComputation(parent, pick, None, None)
    return ShadowComputation(
        parent, None, seating.leg, successor_id)


def compute_and_record_chain(db, *, desk: str,
                             freed_worker_id: int,
                             seat_worker_id: int,
                             door: str | None = None,
                             queue: str | None = None,
                             landed_issue_id: int | None = None
                             ) -> int:
    """The chain reading's one call, in
    :func:`compute_and_record`'s form: compute the
    would-be seating and land its record under the
    experiment's name, in the caller's transaction.
    Returns the shadow row's id."""
    computation = compute_chain_shadow(
        db, seat_worker_id, freed_worker_id=freed_worker_id,
        door=door, queue=queue, landed_issue_id=landed_issue_id)
    return record_computation(
        db, experiment=EXPERIMENT_CHAIN_READING, desk=desk,
        freed_worker_id=freed_worker_id,
        seat_worker_id=seat_worker_id, computation=computation)



# -- the grading --


def _pick_members(pick: dict | None) -> tuple:
    if not pick:
        return ()
    return tuple(
        int(member["issue_id"]) for member in pick.get("members", ()))


def _grade_loose_card(row, member: int, actual: ActualOutcome,
                      taken_elsewhere: bool) -> tuple[str, str]:
    """The class a loose-card pick grades under (GR
    #1927), and its words: the comparison in the
    pick's own terms — the seating that followed took
    the declared card or it did not. Agreement where
    the card stands among the seating's members;
    stale-face where the interval took the card to a
    seating other than the one graded against;
    chose-differently where the seating took other
    work whole; the refill failure's class where it
    filled nothing."""
    card = f"the declared successor, issue {member}"
    actual_members = ", ".join(
        str(m) for m in actual.member_issue_ids)
    under = (
        f"grouping issue {actual.grouping_issue_id}"
        if actual.grouping_issue_id is not None
        else "a loose seating")
    if not actual.seated:
        return (
            GRADE_SHADOW_UNFILLED,
            f"the shadow drew {card} as a loose card; "
            f"the actual filled nothing — {actual.words}")
    if member in actual.member_issue_ids:
        return (
            GRADE_AGREEMENT,
            f"the seating that followed took {card}: "
            f"it stands among the members of {under} "
            f"(members {actual_members})")
    if taken_elsewhere:
        return (
            GRADE_STALE_FACE,
            f"the shadow's pick ({card}, drawn as a "
            f"loose card) went stale in the interval: "
            f"the card stands claimed by a seating "
            f"other than the one graded against, which "
            f"seated {under} (members {actual_members})")
    return (
        GRADE_CHOSE_DIFFERENTLY,
        f"the shadow drew {card} as a loose card; the "
        f"actual seated {under} (members "
        f"{actual_members})")


def _grade_for(row, actual: ActualOutcome,
               taken_elsewhere: bool) -> tuple[str, str]:
    """The class one standing row grades under, and its
    words: the comparison itself, over the row's pick
    or leg and the actual outcome's account."""
    pick = row["pick"]
    leg = row["leg"]
    if pick is not None:
        members = _pick_members(pick)
        if (isinstance(pick, dict)
                and pick.get("form") == PICK_FORM_LOOSE_CARD):
            return _grade_loose_card(
                row, members[0], actual, taken_elsewhere)
        if not actual.seated:
            return (
                GRADE_SHADOW_UNFILLED,
                f"the shadow seated grouping issue "
                f"{row['grouping_issue_id']} (members "
                f"{', '.join(str(m) for m in members)}); the "
                f"actual filled nothing — {actual.words}")
        if (actual.grouping_issue_id == row["grouping_issue_id"]
                and tuple(actual.member_issue_ids) == members):
            return (
                GRADE_AGREEMENT,
                f"the seating that followed took the shadow's "
                f"pick whole — grouping issue "
                f"{row['grouping_issue_id']}, members "
                f"{', '.join(str(m) for m in members)}")
        if taken_elsewhere:
            return (
                GRADE_STALE_FACE,
                f"the shadow's pick (grouping issue "
                f"{row['grouping_issue_id']}, members "
                f"{', '.join(str(m) for m in members)}) went "
                f"stale in the interval: a member stands "
                f"claimed by a seating other than the one "
                f"graded against, which seated grouping issue "
                f"{actual.grouping_issue_id} (members "
                f"{', '.join(str(m) for m in actual.member_issue_ids)})")
        return (
            GRADE_CHOSE_DIFFERENTLY,
            f"the shadow seated grouping issue "
            f"{row['grouping_issue_id']} (members "
            f"{', '.join(str(m) for m in members)}); the "
            f"actual seated grouping issue "
            f"{actual.grouping_issue_id} (members "
            f"{', '.join(str(m) for m in actual.member_issue_ids)})")
    if actual.seated:
        return (
            GRADE_ACTUAL_OVER_LEG,
            f"the shadow stood on the leg {leg}; the seating "
            f"that followed seated grouping issue "
            f"{actual.grouping_issue_id} (members "
            f"{', '.join(str(m) for m in actual.member_issue_ids)})")
    return (
        GRADE_AGREEMENT,
        f"both stood: the shadow on the leg {leg}, the "
        f"actual unfilled — {actual.words}")


def _row_by_id(db, row_id: int):
    found = db.execute(
        "SELECT id, desk, grouping_issue_id, member_issue_id,"
        " pick, leg, computed_at, grade"
        " FROM assignment_shadow WHERE id = %s",
        (row_id,),
    ).fetchone()
    if found is None:
        return None
    return {
        "id": found[0], "desk": found[1],
        "grouping_issue_id": found[2], "member_issue_id": found[3],
        "pick": found[4], "leg": found[5], "computed_at": found[6],
        "grade": found[7],
    }


def _taken_elsewhere(db, row, actual: ActualOutcome) -> bool:
    """A member of the shadow's pick stands claimed by
    a seating other than the one graded against: a Job
    over the member, opened after the computation,
    that is not one of the actual seating's Jobs."""
    members = _pick_members(row["pick"])
    if not members:
        return False
    found = db.execute(
        "SELECT 1 FROM work_records"
        " WHERE desk = %s AND issue_id = ANY(%s)"
        " AND started_at > %s"
        " AND NOT (id = ANY(%s)) LIMIT 1",
        (row["desk"], list(members), row["computed_at"],
         list(actual.job_ids)),
    ).fetchone()
    return found is not None


def grade_row(db, row_id: int, actual: ActualOutcome) -> bool:
    """Grade one standing row against an outcome, in
    the caller's transaction: the row's second half
    lands — its class, its words, its moment. A row
    already graded stands: the first resolution is the
    record's. Returns whether this call graded it."""
    row = _row_by_id(db, row_id)
    if row is None or row["grade"] is not None:
        return False
    taken = (
        _taken_elsewhere(db, row, actual)
        if row["pick"] is not None and actual.seated else False
    )
    grade, detail = _grade_for(row, actual, taken)
    db.execute(
        "UPDATE assignment_shadow"
        " SET grade = %s, grade_detail = %s,"
        " graded_at = clock_timestamp()"
        " WHERE id = %s AND grade IS NULL",
        (grade, detail, row_id),
    )
    return True


def _ungraded_ids(db, desk: str) -> list:
    return [
        int(found[0])
        for found in db.execute(
            "SELECT id FROM assignment_shadow"
            " WHERE desk = %s AND grade IS NULL"
            " ORDER BY computed_at, id",
            (desk,),
        ).fetchall()
    ]


def _seating_facts(db, job_ids: tuple) -> tuple[tuple, int | None]:
    """A seating's members and its grouping, read off
    its Jobs: the members in the Jobs' order, and the
    grouping the board states for them — the umbrella
    the first member stands under, where one stands."""
    if not job_ids:
        return (), None
    rows = db.execute(
        "SELECT j.id, j.issue_id, i.parent_id FROM work_records j"
        " JOIN issues i ON i.id = j.issue_id"
        " WHERE j.id = ANY(%s)",
        (list(job_ids),),
    ).fetchall()
    by_job = {
        int(r[0]): (int(r[1]), r[2]) for r in rows}
    members = tuple(
        by_job[job][0] for job in job_ids if job in by_job)
    grouping = next(
        (by_job[job][1] for job in job_ids
         if job in by_job and by_job[job][1] is not None),
        None)
    return members, grouping


def grade_cycle_outcome(db, *, desk: str, kind: str, summary: str,
                        refs: dict,
                        own_row_id: int | None = None) -> int:
    """Grade against one refill cycle's outcome, in
    the cycle's transaction: the computation the cycle
    itself made grades against the cycle's own outcome
    — refilled or unfilled alike, the refill failure's
    class included — and where the outcome is a
    seating, every older ungraded row of the desk
    grades against it too: it is the next seating that
    stands after each of their computations. Returns
    the rows graded."""
    if kind == "seat.refilled":
        job_ids = tuple(
            int(job) for job in (refs.get("job_ids") or ()))
        members, grouping = _seating_facts(db, job_ids)
        actual = ActualOutcome(
            seated=True, grouping_issue_id=grouping,
            member_issue_ids=members, job_ids=job_ids,
            seat_worker_id=refs.get("seated_worker_id"),
            words=summary)
    else:
        actual = ActualOutcome(
            seated=False,
            grouping_issue_id=refs.get("grouping_issue_id"),
            member_issue_ids=(), job_ids=(), seat_worker_id=None,
            words=summary)
    graded = 0
    if own_row_id is not None:
        graded += 1 if grade_row(db, own_row_id, actual) else 0
    if actual.seated:
        for row_id in _ungraded_ids(db, desk):
            if row_id != own_row_id:
                graded += 1 if grade_row(db, row_id, actual) else 0
    return graded


def grade_standing_against_record(db, *, desk: str) -> int:
    """Grade the desk's ungraded rows against the
    seatings standing in ``work_records``: a seating a
    surface took by its own call (the assignment act
    standing alone) is a resolution the refill's
    cycles never carried, and the first seating
    standing after a row's computation is that row's
    grading. A seating stands while its Jobs stand
    open — a Job its finish closed is a seating that
    stood and was superseded, and grades nothing.
    Each row finds its own earliest later seating —
    the Jobs one act opened share their transaction's
    moment and their worker, and stand together as
    the seating they are. Returns the rows graded."""
    graded = 0
    for row_id in _ungraded_ids(db, desk):
        row = _row_by_id(db, row_id)
        first = db.execute(
            "SELECT id, worker_id, started_at FROM work_records"
            " WHERE desk = %s AND issue_id IS NOT NULL"
            " AND started_at > %s AND finished_at IS NULL"
            " ORDER BY started_at, id LIMIT 1",
            (desk, row["computed_at"]),
        ).fetchone()
        if first is None:
            continue
        job_rows = db.execute(
            "SELECT id FROM work_records"
            " WHERE desk = %s AND worker_id = %s AND started_at = %s"
            " AND issue_id IS NOT NULL AND finished_at IS NULL"
            " ORDER BY id",
            (desk, first[1], first[2]),
        ).fetchall()
        job_ids = tuple(int(r[0]) for r in job_rows)
        members, grouping = _seating_facts(db, job_ids)
        actual = ActualOutcome(
            seated=True, grouping_issue_id=grouping,
            member_issue_ids=members, job_ids=job_ids,
            seat_worker_id=int(first[1]),
            words=f"a seating standing in work_records "
                  f"(Jobs {', '.join(str(j) for j in job_ids)})")
        graded += 1 if grade_row(db, row_id, actual) else 0
    return graded


# -- the record read --


def read_record(db, *, desk: str | None = None,
                limit: int = 50) -> dict:
    """The assignment record, composed for its read
    surface: the refill outcomes (the outbox's seat
    rows, newest first) and the shadow record (newest
    first) — the two halves of the record GR #1187's
    commission names, read together. ``desk`` narrows
    both halves to one desk; ``limit`` bounds each."""
    outcome_sql = (
        "SELECT id, desk, kind, summary, refs, created_at"
        " FROM deliveries"
        " WHERE kind IN ('seat.refilled', 'seat.unfilled')"
    )
    shadow_sql = (
        "SELECT id, experiment, desk, freed_worker_id,"
        " seat_worker_id, grouping_issue_id, member_issue_id,"
        " pick, leg, computed_at, grade, grade_detail, graded_at"
        " FROM assignment_shadow"
    )
    params: list = []
    if desk is not None:
        outcome_sql += " AND desk = %s"
        shadow_sql += " WHERE desk = %s"
        params = [desk, desk]
    outcome_sql += " ORDER BY id DESC LIMIT %s"
    shadow_sql += " ORDER BY id DESC LIMIT %s"
    outcomes = [
        {
            "id": r[0], "desk": r[1], "kind": r[2],
            "summary": r[3], "refs": r[4], "created_at": r[5],
        }
        for r in db.execute(
            outcome_sql,
            (params[0], limit) if desk is not None else (limit,),
        ).fetchall()
    ]
    shadow = [
        {
            "id": r[0], "experiment": r[1], "desk": r[2],
            "freed_worker_id": r[3], "seat_worker_id": r[4],
            "grouping_issue_id": r[5], "member_issue_id": r[6],
            "pick": r[7], "leg": r[8], "computed_at": r[9],
            "grade": r[10], "grade_detail": r[11],
            "graded_at": r[12],
        }
        for r in db.execute(
            shadow_sql,
            (params[1], limit) if desk is not None else (limit,),
        ).fetchall()
    ]
    return {"outcomes": outcomes, "shadow": shadow}
