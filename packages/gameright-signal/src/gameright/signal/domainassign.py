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
  prepped worktree standing, no issue taken: the acts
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
form narrowed to the member, a prepped worktree taken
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

The queues' takes also stand as their own acts —
:func:`take_worktree_entry` and :func:`take_resource_entry`,
each the same UPDATE form, each its own transaction —
for the callers whose work is the take alone.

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
#: incomplete (no prepped worktree stands for its
#: repository — the act fills nothing past the head);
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
    and the prepped worktree the worker was sent to."""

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


# The seating worker's desk: the root of its parentage
# chain, read by walking the relative key up. The chain
# is short (a desk, its seats, their sub-seats); the
# walk is the read the two-column form names.
_ROOT_SQL = """
WITH RECURSIVE chain AS (
    SELECT id, parent_id FROM workers WHERE id = %(worker)s
    UNION ALL
    SELECT w.id, w.parent_id
    FROM workers w JOIN chain c ON w.id = c.parent_id
)
SELECT id FROM chain WHERE parent_id IS NULL
"""

# Choosing and claiming, one statement — the settled
# form. The pick reads the issue_claim view's
# derivation narrowed to this desk's relation in the
# assignments table: an entry naming the desk's root,
# the candidate's repository or standing unbound, the
# asked door or standing unscoped, and a seat cap the
# desk's live holds have not reached (a NULL cap is no
# cap). FOR UPDATE OF the candidate, SKIP LOCKED: a
# row another seating is taking is skipped, never
# waited on and never taken twice. The take's own
# claimed_by IS NULL is the never-displace rule in its
# structural form — against a live hold the statement
# changes zero rows. The desk_tree the cap counts is
# the WITH's own, so the cap the statement reads is
# read inside the act, under the root row's lock.
_CLAIM_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
UPDATE issues AS i
SET claimed_by = %(worker)s, claimed_at = clock_timestamp()
WHERE i.id = (
    SELECT cand.id
    FROM issues AS cand
    JOIN issue_claim AS c ON c.issue_id = cand.id
    WHERE c.can_claim
      AND EXISTS (
          SELECT 1 FROM assignments AS a
          WHERE a.root_worker_id = %(root)s
            AND (a.repository_id IS NULL
                 OR a.repository_id = cand.repository_id)
            AND (a.door IS NULL OR a.door = %(door)s)
            AND (a.seat_cap IS NULL OR (
                SELECT count(*) FROM issues AS h
                WHERE h.claimed_by IN (SELECT id FROM desk_tree)
            ) < a.seat_cap)
      )
    ORDER BY cand.id
    LIMIT 1
    FOR UPDATE OF cand SKIP LOCKED
)
AND i.claimed_by IS NULL
RETURNING i.id, i.repository_id, i.number, i.claimed_at
"""

# The entry that admitted the claim, read back for the
# Job's desk and door as they stood: the assignments
# table is where desks stand named, so the record takes
# its naming from the relation itself. A repository-
# bound entry names the desk for this claim ahead of an
# unbound one, a door-bound ahead of an unscoped one —
# the most specific standing relation is the one that
# admitted it.
_ADMITTING_SQL = """
SELECT name, door FROM assignments
WHERE root_worker_id = %(root)s
  AND (repository_id IS NULL OR repository_id = %(repo)s)
  AND (door IS NULL OR door = %(door)s)
ORDER BY (repository_id IS NULL), (door IS NULL), id
LIMIT 1
"""

# The admitting entry read whole, for the trigger's
# reserve judgement (GR #1826): the entry _ADMITTING_SQL
# names, with its seat cap standing beside its name —
# the cap the claim statement would judge this pick
# against, on the most specific standing relation.
_ADMITTING_FULL_SQL = """
SELECT name, door, seat_cap FROM assignments
WHERE root_worker_id = %(root)s
  AND (repository_id IS NULL OR repository_id = %(repo)s)
  AND (door IS NULL OR door = %(door)s)
ORDER BY (repository_id IS NULL), (door IS NULL), id
LIMIT 1
"""

# The act's pick, read without taking (GR #1826): the
# claim statement's select with the take and the cap
# clause struck — the first issue standing can_claim
# that the desk's relation admits, in the claim's own
# order. What the act would take, before the question
# of whether it may.
_HEAD_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
SELECT cand.id, cand.repository_id, cand.number
FROM issues AS cand
JOIN issue_claim AS c ON c.issue_id = cand.id
WHERE c.can_claim
  AND EXISTS (
      SELECT 1 FROM assignments AS a
      WHERE a.root_worker_id = %(root)s
        AND (a.repository_id IS NULL
             OR a.repository_id = cand.repository_id)
        AND (a.door IS NULL OR a.door = %(door)s)
  )
ORDER BY cand.id
LIMIT 1
"""

# The pick with the cap clause standing, as the claim
# statement judges it: the first admitted issue some
# admitting entry's unreached cap would let the desk
# take. Read after a claim that took nothing, it tells
# a cap's refusal from a locked row's skip.
_TAKEABLE_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
SELECT cand.id
FROM issues AS cand
JOIN issue_claim AS c ON c.issue_id = cand.id
WHERE c.can_claim
  AND EXISTS (
      SELECT 1 FROM assignments AS a
      WHERE a.root_worker_id = %(root)s
        AND (a.repository_id IS NULL
             OR a.repository_id = cand.repository_id)
        AND (a.door IS NULL OR a.door = %(door)s)
        AND (a.seat_cap IS NULL OR (
            SELECT count(*) FROM issues AS h
            WHERE h.claimed_by IN (SELECT id FROM desk_tree)
        ) < a.seat_cap)
  )
ORDER BY cand.id
LIMIT 1
"""

# The grouping pick (GR #1826, the revised draw): the
# first umbrella, in the record's standing order, that
# stands as a grouping for this desk — the umbrella
# standing open, a member standing open, no member
# standing claimed (a claimed member is a grouping
# already taken, not one standing for the draw), and
# every member admitted by the desk's relation under
# the door narrowing, in the claim statement's own
# admission form. The pick reads the derived parentage
# alone; no grouping is recorded anywhere in this
# layer for it to read instead.
_GROUPING_SQL = """
SELECT u.id, u.number, u.repository_id
FROM issues AS u
WHERE u.state = 'open'
  AND EXISTS (
      SELECT 1 FROM issues AS m WHERE m.parent_id = u.id)
  AND EXISTS (
      SELECT 1 FROM issues AS m
      WHERE m.parent_id = u.id AND m.state = 'open')
  AND NOT EXISTS (
      SELECT 1 FROM issues AS m
      WHERE m.parent_id = u.id
        AND m.claimed_by IS NOT NULL)
  AND NOT EXISTS (
      SELECT 1 FROM issues AS m
      WHERE m.parent_id = u.id
        AND NOT EXISTS (
            SELECT 1 FROM assignments AS a
            WHERE a.root_worker_id = %(root)s
              AND (a.repository_id IS NULL
                   OR a.repository_id = m.repository_id)
              AND (a.door IS NULL OR a.door = %(door)s)
        )
  )
ORDER BY u.id
LIMIT 1
"""

# A grouping's members, in the record's order, with
# the claim derivation's standing for each.
_MEMBERS_SQL = """
SELECT m.id, m.number, m.repository_id, m.state,
       m.blocked_by, c.can_claim
FROM issues AS m
JOIN issue_claim AS c ON c.issue_id = m.id
WHERE m.parent_id = %(umbrella)s
ORDER BY m.id
"""

# The claim statement narrowed to one named member of
# a grouping: the same choosing-and-claiming form —
# the view's derivation, the desk's relation, the cap
# clause read inside the act — with the pick standing
# on the member the grouping names. FOR UPDATE's skip
# stands in the take's own claimed_by IS NULL, as the
# act's form carries it: against a live hold the
# statement changes zero rows.
_CLAIM_ONE_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
UPDATE issues AS i
SET claimed_by = %(worker)s, claimed_at = clock_timestamp()
WHERE i.id = %(issue)s
  AND i.claimed_by IS NULL
  AND EXISTS (
      SELECT 1 FROM issue_claim AS c
      WHERE c.issue_id = i.id AND c.can_claim
  )
  AND EXISTS (
      SELECT 1 FROM assignments AS a
      WHERE a.root_worker_id = %(root)s
        AND (a.repository_id IS NULL
             OR a.repository_id = i.repository_id)
        AND (a.door IS NULL OR a.door = %(door)s)
        AND (a.seat_cap IS NULL OR (
            SELECT count(*) FROM issues AS h
            WHERE h.claimed_by IN (SELECT id FROM desk_tree)
        ) < a.seat_cap)
  )
RETURNING i.id, i.repository_id, i.number, i.claimed_at
"""

# The desk tree's live claim holds, counted as the
# claim statement counts them.
_HOLDS_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
SELECT count(*) FROM issues AS h
WHERE h.claimed_by IN (SELECT id FROM desk_tree)
"""

# The worktree take: the documented queue form. An
# entry stands 'prepped' only once its preparation is
# done; the take is oldest-prepped first.
_WORKTREE_TAKE_SQL = """
UPDATE worktree_queue
SET state = 'taken', taken_at = clock_timestamp()
WHERE id = (
    SELECT id FROM worktree_queue
    WHERE state = 'prepped' AND repository_id = %(repo)s
    ORDER BY prepped_at, id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
RETURNING id, name, path
"""

# The resource take, the same form: the next queued
# entry in the named queue that stands for this worker
# (an entry naming the worker, or naming none), oldest
# first, standing 'started' with its worker and issue
# stamped.
_RESOURCE_TAKE_SQL = """
UPDATE resource_queue
SET state = 'started', started_at = clock_timestamp(),
    worker_id = %(worker)s, issue_id = %(issue)s
WHERE id = (
    SELECT id FROM resource_queue
    WHERE queue = %(queue)s AND state = 'queued'
      AND (worker_id IS NULL OR worker_id = %(worker)s)
    ORDER BY queued_at, id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
RETURNING id
"""

_JOB_SQL = """
INSERT INTO work_records
    (worker_id, issue_id, desk, door,
     resource_queue_id, worktree_queue_id)
VALUES (%(worker)s, %(issue)s, %(desk)s, %(door)s,
        %(gate)s, %(tree)s)
RETURNING id
"""

_LINK_SQL = """
UPDATE worktree_queue SET job_id = %(job)s WHERE id = %(tree)s
"""


def _worker(db, worker_id: int):
    row = db.execute(
        "SELECT id, standing FROM workers WHERE id = %s",
        (worker_id,),
    ).fetchone()
    if row is None:
        raise AssignmentRefusal(
            f"no worker stands with id {worker_id} — "
            "a seating names a worker the table holds"
        )
    if row[1] != "open":
        raise AssignmentRefusal(
            f"worker {worker_id} stands {row[1]} — "
            "a finished worker takes no seating"
        )
    return row


def _desk_root(db, worker_id: int) -> int:
    row = db.execute(_ROOT_SQL, {"worker": worker_id}).fetchone()
    return row[0]


def staged_grouping(db, worker_id: int, *,
                    door: str | None = None) -> GroupingHead | None:
    """The grouping the draw would take for one
    worker's desk, read without taking (GR #1826): the
    first grouping standing for the desk in the
    record's order — an umbrella whose members the
    desk's relation admits whole, a member standing
    open, none standing claimed — with its members,
    its readiness read off the umbrella's own record,
    the entry that would admit its first open member,
    and the desk's live holds: the reads the seat-refill
    trigger judges readiness and the reserve against
    before it calls the draw. None where no grouping
    stands for the desk. The read takes nothing and
    locks nothing; the draw's own take remains the
    authority, and its account of a failed leg stands
    beside this read in :class:`GroupingSeating`."""
    root = _desk_root(db, worker_id)
    umbrella = db.execute(
        _GROUPING_SQL, {"root": root, "door": door}
    ).fetchone()
    if umbrella is None:
        return None
    umbrella_id, umbrella_number, umbrella_repo = umbrella
    members = tuple(
        GroupingMember(
            issue_id=int(row[0]), issue_number=int(row[1]),
            repository_id=int(row[2]), state=row[3],
            blocked_by=int(row[4]) if row[4] is not None else None,
            can_claim=bool(row[5]))
        for row in db.execute(
            _MEMBERS_SQL, {"umbrella": umbrella_id}).fetchall()
    )
    unready = db.execute(
        "SELECT 1 FROM issue_labels"
        " WHERE issue_id = %s AND label = %s",
        (umbrella_id, GROUPING_UNREADY_LABEL),
    ).fetchone()
    first_open = next(m for m in members if m.state == "open")
    admitting = db.execute(
        _ADMITTING_FULL_SQL,
        {"root": root, "repo": first_open.repository_id,
         "door": door},
    ).fetchone()
    holds = db.execute(_HOLDS_SQL, {"root": root}).fetchone()[0]
    return GroupingHead(
        umbrella_id=int(umbrella_id),
        umbrella_number=int(umbrella_number),
        umbrella_repository_id=int(umbrella_repo),
        ready=unready is None,
        members=members,
        desk=admitting[0] if admitting else "",
        seat_cap=admitting[2] if admitting else None,
        holds=int(holds),
    )


def assign_grouping_in(db, worker_id: int, grouping: GroupingHead, *,
                       door: str | None = None,
                       queue: str | None = None) -> GroupingSeating:
    """Take one grouping whole, in the caller's
    transaction (GR #1826): the assignment act's
    statements per member, committing nothing,
    returning the draw's account of itself — the
    seatings in a :class:`GroupingSeating`, or the leg
    it stood on and the member it names.

    The desk root is locked first, as the act locks
    it; then, for every member standing open, in the
    record's order: the claim taken by the claim
    statement's form narrowed to the member, the
    prepped worktree taken for the member's repository,
    and the Job opened — the named gate, where one
    stands, taken once for the seating and carried on
    its first Job. A member standing closed is work
    already done and stands passed in the record's
    order, not taken. On a leg the caller rolls its
    transaction back to the savepoint it set before the
    call — the claims and takes stand in the caller's
    transaction until it does, so a grouping is never
    seated in part — and on a seating the caller
    commits. A worker the table does not hold, or one
    standing finished, refuses by name
    (:class:`AssignmentRefusal`), as the act's own form
    refuses."""
    _worker(db, worker_id)
    root = _desk_root(db, worker_id)
    db.execute(
        "SELECT id FROM workers WHERE id = %s FOR UPDATE",
        (root,),
    )
    assignments: list = []
    gate_id = None
    gate_pending = queue is not None
    for member in grouping.open_members:
        claimed = db.execute(
            _CLAIM_ONE_SQL,
            {"worker": worker_id, "root": root, "door": door,
             "issue": member.issue_id},
        ).fetchone()
        if claimed is None:
            standing = db.execute(
                "SELECT state, blocked_by, claimed_by"
                " FROM issues WHERE id = %s",
                (member.issue_id,),
            ).fetchone()
            if standing is None or standing[2] is not None:
                leg = LEG_CONTENDED
            elif standing[0] != "open" or standing[1] is not None:
                leg = LEG_MEMBER_STANDING
            else:
                leg = LEG_AT_CAP
            return GroupingSeating(
                (), leg, member.issue_id, member.issue_number,
                member.repository_id)
        issue_id, repository_id, number, claimed_at = claimed
        tree = db.execute(
            _WORKTREE_TAKE_SQL, {"repo": repository_id}
        ).fetchone()
        if tree is None:
            return GroupingSeating(
                (), LEG_HEAD_UNPREPARED,
                int(issue_id), int(number), int(repository_id))
        job_gate = None
        if gate_pending:
            gate = db.execute(
                _RESOURCE_TAKE_SQL,
                {"queue": queue, "worker": worker_id,
                 "issue": issue_id},
            ).fetchone()
            if gate is None:
                return GroupingSeating(
                    (), LEG_GATE_EMPTY,
                    int(issue_id), int(number), int(repository_id))
            gate_id = gate[0]
            job_gate = gate_id
            gate_pending = False
        admitting = db.execute(
            _ADMITTING_SQL,
            {"root": root, "repo": repository_id, "door": door},
        ).fetchone()
        desk = admitting[0] if admitting else ""
        job_door = door or (admitting[1] if admitting else None) or ""
        job_id = db.execute(
            _JOB_SQL,
            {"worker": worker_id, "issue": issue_id,
             "desk": desk, "door": job_door,
             "gate": job_gate, "tree": tree[0]},
        ).fetchone()[0]
        db.execute(_LINK_SQL, {"job": job_id, "tree": tree[0]})
        assignments.append(Assignment(
            job_id=job_id,
            issue_id=int(issue_id),
            repository_id=int(repository_id),
            issue_number=int(number),
            worker_id=worker_id,
            desk=desk,
            door=job_door,
            worktree_queue_id=tree[0],
            worktree_name=tree[1],
            worktree_path=tree[2],
            resource_queue_id=job_gate,
            claimed_at=claimed_at,
        ))
    return GroupingSeating(
        tuple(assignments), None, None, None, None)


def _named_leg(db, issue_id: int) -> Seating:
    """The leg a take narrowed to one named card
    stands on, read off the card's own standing in the
    grouping draw's per-member vocabulary (GR #1927):
    a card the table does not hold is no work standing
    for the take; a held card is contended; a card
    standing closed or blocked stands on its standing;
    a card open, unheld, and unblocked that the claim
    still refused is the cap's or the relation's
    refusal, which the claim statement's form names
    at-cap beside the grouping draw's member read."""
    standing = db.execute(
        "SELECT state, blocked_by, claimed_by, number,"
        " repository_id FROM issues WHERE id = %s",
        (issue_id,),
    ).fetchone()
    if standing is None:
        return Seating(None, LEG_NO_WORK, issue_id, None, None)
    state, blocked_by, claimed_by, number, repository_id = standing
    if claimed_by is not None:
        leg = LEG_CONTENDED
    elif state != "open" or blocked_by is not None:
        leg = LEG_MEMBER_STANDING
    else:
        leg = LEG_AT_CAP
    return Seating(
        None, leg, issue_id, int(number), int(repository_id))


def assign_next_in(db, worker_id: int, *, door: str | None = None,
                   queue: str | None = None,
                   issue_id: int | None = None) -> Seating:
    """Seat one worker, in the caller's transaction
    (GR #1826): the assignment act's statements,
    committing nothing, returning the act's account of
    itself — the :class:`Assignment` in a
    :class:`Seating`, or the leg it stood on.

    The statements are :func:`assign_next`'s own, in
    its order: the desk root locked, the claim chosen
    and taken, the worktree and the named gate taken,
    the Job opened and named back. On a leg the caller
    rolls its transaction back to the savepoint it set
    before the call — the claim the act took on the
    way stands in the caller's transaction until it
    does, exactly as the act's own form rolls the whole
    act back — and on a seating the caller commits. A
    worker the table does not hold, or one standing
    finished, refuses by name (:class:`AssignmentRefusal`),
    as the act's own form refuses.

    ``issue_id`` narrows the take to the one card it
    names (GR #1927): the claim stands on the named
    card in the claim-one statement's form, and a
    claim that takes nothing reads its leg off the
    named card's standing (:func:`_named_leg`) instead
    of the pick's. Unnamed, the act's own pick stands,
    as it always has.
    """
    _worker(db, worker_id)
    root = _desk_root(db, worker_id)
    db.execute(
        "SELECT id FROM workers WHERE id = %s FOR UPDATE",
        (root,),
    )
    if issue_id is not None:
        claimed = db.execute(
            _CLAIM_ONE_SQL,
            {"worker": worker_id, "root": root, "door": door,
             "issue": issue_id},
        ).fetchone()
        if claimed is None:
            return _named_leg(db, issue_id)
    else:
        claimed = db.execute(
            _CLAIM_SQL,
            {"worker": worker_id, "root": root, "door": door},
        ).fetchone()
        if claimed is None:
            head = db.execute(
                _HEAD_SQL, {"root": root, "door": door}
            ).fetchone()
            if head is None:
                return Seating(None, LEG_NO_WORK, None, None, None)
            takeable = db.execute(
                _TAKEABLE_SQL, {"root": root, "door": door}
            ).fetchone()
            leg = LEG_CONTENDED if takeable is not None else LEG_AT_CAP
            return Seating(
                None, leg, int(head[0]), int(head[2]), int(head[1]))
    issue_id, repository_id, number, claimed_at = claimed
    tree = db.execute(
        _WORKTREE_TAKE_SQL, {"repo": repository_id}
    ).fetchone()
    if tree is None:
        return Seating(
            None, LEG_HEAD_UNPREPARED,
            int(issue_id), int(number), int(repository_id))
    gate_id = None
    if queue is not None:
        gate = db.execute(
            _RESOURCE_TAKE_SQL,
            {"queue": queue, "worker": worker_id,
             "issue": issue_id},
        ).fetchone()
        if gate is None:
            return Seating(
                None, LEG_GATE_EMPTY,
                int(issue_id), int(number), int(repository_id))
        gate_id = gate[0]
    admitting = db.execute(
        _ADMITTING_SQL,
        {"root": root, "repo": repository_id, "door": door},
    ).fetchone()
    desk = admitting[0] if admitting else ""
    job_door = door or (admitting[1] if admitting else None) or ""
    job_id = db.execute(
        _JOB_SQL,
        {"worker": worker_id, "issue": issue_id,
         "desk": desk, "door": job_door,
         "gate": gate_id, "tree": tree[0]},
    ).fetchone()[0]
    db.execute(_LINK_SQL, {"job": job_id, "tree": tree[0]})
    assignment = Assignment(
        job_id=job_id,
        issue_id=issue_id,
        repository_id=repository_id,
        issue_number=number,
        worker_id=worker_id,
        desk=desk,
        door=job_door,
        worktree_queue_id=tree[0],
        worktree_name=tree[1],
        worktree_path=tree[2],
        resource_queue_id=gate_id,
        claimed_at=claimed_at,
    )
    return Seating(
        assignment, None,
        int(issue_id), int(number), int(repository_id))


def assign_next(db, worker_id: int, *, door: str | None = None,
                queue: str | None = None,
                issue_id: int | None = None) -> Assignment | None:
    """Seat one worker: the assignment act, whole.

    One transaction against the domain schema. The
    worker's desk root row is locked first (seatings
    under one desk serialize on it); the claim statement
    chooses and claims; the worktree take and, when
    ``queue`` names one, the resource take follow in
    the same transaction; the Job opens and the tree
    names it back. Any leg standing missing rolls the
    whole act back and the call returns None — the acts
    stand or fall together. On success the act commits
    and returns the :class:`Assignment`.

    ``door`` is the door the seating stands under; an
    assignments entry scoped to another door does not
    admit it, and an unscoped entry admits any door.
    ``queue`` names the resource queue whose standing
    entry gates the claim ('gpu' or 'heavy-cpu', the
    schema's own set); unnamed, the Job carries no gate.

    The act's statements stand in
    :func:`assign_next_in`; this form is its
    transaction discipline over them — the commit on a
    seating, the rollback and None on a leg — unchanged
    from the act as first built.
    """
    try:
        seating = assign_next_in(
            db, worker_id, door=door, queue=queue,
            issue_id=issue_id)
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        raise
    if seating.assignment is None:
        db.rollback()
        return None
    db.commit()
    return seating.assignment


def take_worktree_entry(db, repository_id: int) -> dict | None:
    """The worktree take as its own act: the next
    prepped entry for the repository, standing 'taken',
    committed — or None when no prepped entry stands.
    The Job that takes it in the assignment act links
    itself in the same transaction there; a caller
    taking a tree alone names its Job on the row when
    the Job opens."""
    try:
        row = db.execute(
            _WORKTREE_TAKE_SQL, {"repo": repository_id}
        ).fetchone()
        if row is None:
            db.rollback()
            return None
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        raise
    return {"id": row[0], "name": row[1], "path": row[2]}


def take_resource_entry(db, queue: str, *, worker_id: int | None = None,
                        issue_id: int | None = None) -> dict | None:
    """The resource take as its own act: the next queued
    entry in the named queue standing for the named
    worker (or naming none), standing 'started',
    committed — or None when no entry stands. The
    worker and issue the entry is stamped with are the
    act's own when named, else the entry's standing
    worker and no issue."""
    try:
        row = db.execute(
            """
            UPDATE resource_queue
            SET state = 'started',
                started_at = clock_timestamp(),
                worker_id = COALESCE(%(worker)s::bigint, worker_id),
                issue_id = %(issue)s::bigint
            WHERE id = (
                SELECT id FROM resource_queue
                WHERE queue = %(queue)s AND state = 'queued'
                  AND (%(worker)s::bigint IS NULL OR worker_id IS NULL
                       OR worker_id = %(worker)s::bigint)
                ORDER BY queued_at, id
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING id, worker_id, issue_id
            """,
            {"queue": queue, "worker": worker_id,
             "issue": issue_id},
        ).fetchone()
        if row is None:
            db.rollback()
            return None
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        raise
    return {"id": row[0], "worker_id": row[1], "issue_id": row[2]}
