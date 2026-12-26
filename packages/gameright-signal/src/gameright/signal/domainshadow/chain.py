from __future__ import annotations
import re
from .. import assigner, domainassign
from .vocabulary import EXPERIMENT_CHAIN_READING, LEG_REFUSED, PICK_FORM_LOOSE_CARD, ShadowComputation, _DECL_ISSUE, _DECL_OTHER, _DECL_TERMINAL
from .standing_draw import compute_shadow, record_computation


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
