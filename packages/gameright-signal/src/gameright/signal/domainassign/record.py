from __future__ import annotations

"""The assignment record, carried in (GR #2043): the
desks' standing entries in the ``assignments`` table,
stood by one idempotent act.

The locked design (GR #1760, §05) puts the assignment
facts in this table: which root's workers may take
which issues, under what caps — and the parties named
in it, the desks and Orchestrators, whose relations
the page places from it. The table is the record
itself: unlike ``standing_groupings``, which derives
one-way from the board's parentage, no upstream record
stands for the derivation to read — the relation is
authored data, and until this act nothing authored it.
The only writes the table had ever taken stood in test
fixtures; the derivations over it (``issue_claim``,
``standing_relations``, the router's owning-desk join,
the assignment draw) stood built and correct over an
empty ground, and ``can_claim`` read 0 on every issue
in the corpus.

The record, as the act states it: one entry per desk.
A desk is named by its repository (the house's standing
rule), owns that repository, and takes its work across
the repository's doors — the entry's door stands
unscoped (NULL), the form the draw already reads as
every door; a desk whose pools split by door takes
door-scoped entries when its record states them. The
seat cap is the desk's standing cap where the
installation rules one as a single number, and NULL —
no cap stated — where none stands: the act does not
invent a limit the record does not carry. The caps
ride the deployment's declaration (``assignment_caps``,
repo -> cap), beside the repos it declares; the desks
and their repositories are the declaration's repos
themselves.

The act is idempotent and states its own read-back:
a desk root already standing is the entry's root (the
worker writer's desk join joins seats to a row already
standing under the desk's name — this act stands that
row, kind ``desk``, standing open, the repository's
name as its canonical name); an entry already standing
in the stated form is left untouched; an entry whose
stated form moved (a cap changed on the Author's word)
is updated in place, and the schema's closing trigger
carries the prior version into the history twin. The
manifest the act returns reads the derivation back —
the relations standing for the record's desks and the
can_claim count per named repository — so the act's
own report is the derivation's state, not the writes'.
"""

from dataclasses import dataclass


class AssignmentRecordError(Exception):
    """The record cannot stand as stated: a repository
    it names does not stand in the domain layer. The
    corpus population is the record's ground — populate
    the repository first; the act mints no repository
    row of its own."""


@dataclass(frozen=True)
class DeskAssignment:
    """One desk's entry in the assignment record: the
    desk's name (its repository's name, by the house's
    rule), the repository it owns (``owner/name``), the
    door it is scoped to (None: every door), and its
    seat cap (None: no cap stated)."""

    desk: str
    repo: str
    door: str | None = None
    seat_cap: int | None = None


def record_for(repos, caps=None) -> tuple[DeskAssignment, ...]:
    """The assignment record a deployment's declaration
    states: one entry per declared repository, the desk
    named by the repository's name, the cap the
    declaration rules for that repository where it
    rules one (``caps``: repo -> cap)."""
    caps = caps or {}
    record = []
    for repo in repos:
        owner, _, name = str(repo).partition("/")
        if not owner or not name:
            raise AssignmentRecordError(
                f"the record names a repository as owner/name; "
                f"{repo!r} is not one")
        record.append(DeskAssignment(
            desk=name, repo=f"{owner}/{name}",
            seat_cap=caps.get(f"{owner}/{name}")))
    return tuple(record)


def _repository_id(db, repo: str) -> int:
    owner, _, name = repo.partition("/")
    row = db.execute(
        "SELECT id FROM repositories WHERE owner = %s AND name = %s",
        (owner, name)).fetchone()
    if row is None:
        raise AssignmentRecordError(
            f"the record names {repo}, and no repository row "
            f"stands for it in the domain layer — populate the "
            f"repository first (the corpus is the record's "
            f"ground; the act mints no repository row)")
    return int(row[0])


def _desk_root(db, desk: str) -> tuple[int, bool]:
    """The desk's root worker row, stood where none
    stands: (root id, stood-by-this-act). The row the
    writer's desk join joins seats to — a row already
    standing under the desk's name; the join mints no
    root, so the record's act stands it."""
    row = db.execute(
        "SELECT id FROM workers WHERE name = %s AND parent_id IS NULL"
        " ORDER BY id LIMIT 1",
        (desk,)).fetchone()
    if row is not None:
        return int(row[0]), False
    root = db.execute(
        "INSERT INTO workers (name, kind, standing)"
        " VALUES (%s, 'desk', 'open') RETURNING id",
        (desk,)).fetchone()[0]
    return int(root), True


def _carry_entry(db, entry: DeskAssignment) -> dict:
    repository_id = _repository_id(db, entry.repo)
    root, root_stood = _desk_root(db, entry.desk)
    row = db.execute(
        "SELECT id, name, seat_cap FROM assignments"
        " WHERE root_worker_id = %s AND repository_id = %s"
        " AND door IS NOT DISTINCT FROM %s",
        (root, repository_id, entry.door)).fetchone()
    if row is None:
        assignment_id = db.execute(
            "INSERT INTO assignments"
            " (root_worker_id, name, repository_id, door, seat_cap)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (root, entry.desk, repository_id, entry.door,
             entry.seat_cap)).fetchone()[0]
        act = "stood"
    else:
        assignment_id = int(row[0])
        if row[1] == entry.desk and row[2] == entry.seat_cap:
            act = "already-standing"
        else:
            # The stated form moved (a cap changed on the
            # Author's word): update in place; the
            # schema's closing trigger carries the prior
            # version into the history twin.
            db.execute(
                "UPDATE assignments SET name = %s, seat_cap = %s"
                " WHERE id = %s",
                (entry.desk, entry.seat_cap, assignment_id))
            act = "updated"
    return {
        "desk": entry.desk, "repo": entry.repo,
        "root_worker_id": root, "root_stood": root_stood,
        "assignment_id": int(assignment_id), "act": act,
        "door": entry.door, "seat_cap": entry.seat_cap,
    }


def carry_in(db, record) -> dict:
    """Carry the assignment record into the domain
    layer, in the caller's transaction: stand each
    desk's root and entry, then read the derivation
    back. Returns the manifest — one line of fact per
    entry (what the act did), the relations standing
    for the record's desks, and the can_claim count
    per named repository, read after the writes, so
    the act's report is the derivation's own state."""
    entries = [_carry_entry(db, entry) for entry in record]
    relations = db.execute(
        "SELECT count(*) FROM standing_relations"
        " WHERE root_worker_id = ANY(%s)",
        ([e["root_worker_id"] for e in entries],)).fetchone()[0]
    can_claim = {}
    for entry in entries:
        can_claim[entry["repo"]] = int(db.execute(
            "SELECT count(*) FROM issue_claim c"
            " JOIN issues i ON i.id = c.issue_id"
            " WHERE i.repository_id = %s AND c.can_claim",
            (_repository_id(db, entry["repo"]),)).fetchone()[0])
    return {
        "act": "assignment-record",
        "entries": entries,
        "standing_relations": int(relations),
        "can_claim": can_claim,
    }
