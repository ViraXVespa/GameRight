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

The desk form (GR #2808): the desks are the Author's
side chats, not the repositories — a repository is a
desk's claim ground, not its identity. The deployment
may therefore declare its desks directly (``desks``:
per desk its chat's name, its repository where it owns
one, its cap where one is ruled), and the act gains
the forms the declaration needs. A desk owning no
repository stands **unbound**: its entry's
``repository_id`` is NULL, the schema's own stated form
("the relation stated without a repository scope"),
and the draw over any repository reads nothing for it.
A stated desk whose repository's binding already
stands under another name **renames in place**: the
binding is the desk's ground, the name is the desk's
own, and the twins carry the prior form. And the
reconcile act (:func:`reconcile_in`) stands a stated
set whole: a desk standing in the layer that the
statement does not name is **retired** — its entries
removed (the twin carries them) and its root's
standing closed, in the worker record's own close
form. Two guards bound the repo-derived carry-in,
stated here so no invocation widens past them: it
never re-stands a root that stands closed (a retired
desk is re-stood only by a declaration naming it), and
it never renames a root the assignments bind to a
repository.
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
    rule, where the record derives it from the
    repository; the chat's name, where the deployment
    declares the desk itself), the repository it owns
    (``owner/name``; None: the unbound entry — the desk
    owns no repository), the door it is scoped to
    (None: every door), and its seat cap (None: no cap
    stated)."""

    desk: str
    repo: str | None = None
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


def desks_for(declaration) -> tuple[DeskAssignment, ...]:
    """The assignment record a deployment's desk
    declaration states (GR #2808): one entry per
    declared desk, the desk named by its chat's name —
    the desks are the side chats — with the repository
    it owns where the declaration names one (a desk
    naming none stands unbound), the door it is scoped
    to, and the cap it rules, each where stated. A
    declaration entry is a mapping carrying ``name``
    and, where they stand, ``repo``, ``door`` and
    ``seat_cap``; a stated repository is named as
    owner/name, as everywhere in this record."""
    record = []
    for entry in declaration:
        if not isinstance(entry, dict):
            raise AssignmentRecordError(
                f"the desk declaration states each desk as a "
                f"mapping; {entry!r} is not one")
        name = str(entry.get("name") or "").strip()
        if not name:
            raise AssignmentRecordError(
                "the desk declaration names every desk; an "
                "entry carries no name")
        repo = entry.get("repo")
        if repo is not None:
            repo = str(repo)
            owner, _, repo_name = repo.partition("/")
            if not owner or not repo_name:
                raise AssignmentRecordError(
                    f"the declaration names a repository as "
                    f"owner/name; {repo!r} is not one")
        cap = entry.get("seat_cap")
        record.append(DeskAssignment(
            desk=name, repo=repo,
            door=entry.get("door") or None,
            seat_cap=None if cap is None else int(cap)))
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


def _root_named(db, desk: str):
    """The root worker row standing under a desk's
    name, or None: (id, standing). Any kind — a row
    already standing under the name is the desk's root
    (the writer's desk join joins seats to it), as the
    record has always read it."""
    row = db.execute(
        "SELECT id, standing FROM workers"
        " WHERE name = %s AND parent_id IS NULL"
        " ORDER BY id LIMIT 1",
        (desk,)).fetchone()
    if row is None:
        return None
    return int(row[0]), row[1]


def _bound_root(db, repository_id: int, door):
    """The root the assignments bind to a repository
    (at the entry's door scope), or None: (root id,
    the name the root stands under, its standing). The
    binding is the desk's ground — where it stands, it
    names the desk whatever name the root carries."""
    row = db.execute(
        "SELECT a.root_worker_id, w.name, w.standing"
        " FROM assignments a"
        " JOIN workers w ON w.id = a.root_worker_id"
        " WHERE a.repository_id = %s"
        " AND a.door IS NOT DISTINCT FROM %s"
        " ORDER BY a.id LIMIT 1",
        (repository_id, door)).fetchone()
    if row is None:
        return None
    return int(row[0]), row[1], row[2]


def _carry_entry(db, entry: DeskAssignment,
                 restand: bool = False) -> dict:
    repository_id = (_repository_id(db, entry.repo)
                     if entry.repo is not None else None)
    root = None
    root_stood = False
    root_standing = None
    renamed_from = None
    if repository_id is not None:
        bound = _bound_root(db, repository_id, entry.door)
        if bound is not None:
            root, bound_name, root_standing = bound
            if bound_name != entry.desk:
                if not restand:
                    # The guards (GR #2808): the
                    # repo-derived carry-in never renames
                    # a bound root — the name is the
                    # desk's own, moved only by a
                    # declaration naming the desk.
                    return {
                        "desk": entry.desk, "repo": entry.repo,
                        "root_worker_id": root,
                        "root_stood": False,
                        "assignment_id": None,
                        "act": "bound-to-another-name",
                        "bound_name": bound_name,
                        "door": entry.door,
                        "seat_cap": entry.seat_cap,
                    }
                # The rename in place (GR #2808): the
                # stated desk names the root its
                # repository binds; the root and every
                # entry under it take the name, and the
                # closing triggers carry the prior form
                # into the history twins.
                db.execute(
                    "UPDATE workers SET name = %s WHERE id = %s",
                    (entry.desk, root))
                db.execute(
                    "UPDATE assignments SET name = %s"
                    " WHERE root_worker_id = %s",
                    (entry.desk, root))
                renamed_from = bound_name
    if root is None:
        named = _root_named(db, entry.desk)
        if named is not None:
            root, root_standing = named
        else:
            root = db.execute(
                "INSERT INTO workers (name, kind, standing)"
                " VALUES (%s, 'desk', 'open') RETURNING id",
                (entry.desk,)).fetchone()[0]
            root_stood = True
            root_standing = "open"
    if root_standing != "open":
        if not restand:
            # The guards (GR #2808): the repo-derived
            # carry-in never re-stands a root that stands
            # closed — a retired desk is re-stood only
            # by a declaration naming it.
            return {
                "desk": entry.desk, "repo": entry.repo,
                "root_worker_id": root,
                "root_stood": False,
                "assignment_id": None,
                "act": "retired-standing",
                "door": entry.door,
                "seat_cap": entry.seat_cap,
            }
        db.execute(
            "UPDATE workers SET standing = 'open'"
            " WHERE id = %s",
            (root,))
    row = db.execute(
        "SELECT id, name, seat_cap FROM assignments"
        " WHERE root_worker_id = %s"
        " AND repository_id IS NOT DISTINCT FROM %s"
        " AND door IS NOT DISTINCT FROM %s",
        (root, repository_id, entry.door)).fetchone()
    if row is None:
        assignment_id = db.execute(
            "INSERT INTO assignments"
            " (root_worker_id, name, repository_id, door, seat_cap)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (root, entry.desk, repository_id, entry.door,
             entry.seat_cap)).fetchone()[0]
        act = "renamed" if renamed_from else "stood"
    else:
        assignment_id = int(row[0])
        if row[1] == entry.desk and row[2] == entry.seat_cap:
            act = "renamed" if renamed_from else "already-standing"
        else:
            # The stated form moved (a cap changed on the
            # Author's word): update in place; the
            # schema's closing trigger carries the prior
            # version into the history twin.
            db.execute(
                "UPDATE assignments SET name = %s, seat_cap = %s"
                " WHERE id = %s",
                (entry.desk, entry.seat_cap, assignment_id))
            act = "renamed" if renamed_from else "updated"
    result = {
        "desk": entry.desk, "repo": entry.repo,
        "root_worker_id": root, "root_stood": root_stood,
        "assignment_id": int(assignment_id), "act": act,
        "door": entry.door, "seat_cap": entry.seat_cap,
    }
    if renamed_from:
        result["renamed_from"] = renamed_from
    return result


def _retire_desk(db, root: int, name: str) -> dict:
    """Retire one desk (GR #2808): its assignment
    entries are removed — the schema's closing trigger
    carries each into the history twin — and its
    root's standing closes, in the worker record's own
    close form (``finished``), the twin carrying the
    open form. The desk's workers keep their parentage
    and their record whole; what ends is the desk
    standing, not the history under it."""
    removed = db.execute(
        "DELETE FROM assignments WHERE root_worker_id = %s"
        " RETURNING id",
        (root,)).fetchall()
    db.execute(
        "UPDATE workers SET standing = 'finished'"
        " WHERE id = %s AND standing = 'open'",
        (root,))
    return {
        "desk": name, "root_worker_id": root,
        "act": "retired", "entries_removed": len(removed),
    }


def _read_back(db, entries) -> tuple[int, dict]:
    """The derivation read back over a record's roots:
    the relations standing for them, and the can_claim
    count per named repository (an unbound entry names
    none, and reads none)."""
    relations = db.execute(
        "SELECT count(*) FROM standing_relations"
        " WHERE root_worker_id = ANY(%s)",
        ([e["root_worker_id"] for e in entries],)).fetchone()[0]
    can_claim = {}
    for entry in entries:
        if entry["repo"] is None:
            continue
        can_claim[entry["repo"]] = int(db.execute(
            "SELECT count(*) FROM issue_claim c"
            " JOIN issues i ON i.id = c.issue_id"
            " WHERE i.repository_id = %s AND c.can_claim",
            (_repository_id(db, entry["repo"]),)).fetchone()[0])
    return int(relations), can_claim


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
    relations, can_claim = _read_back(db, entries)
    return {
        "act": "assignment-record",
        "entries": entries,
        "standing_relations": relations,
        "can_claim": can_claim,
    }


def reconcile_in(db, record) -> dict:
    """Stand a stated desk set whole (GR #2808), in the
    caller's transaction: each stated desk is carried
    in under the declaration's own authority (a stated
    desk stands — renamed in place where its
    repository's binding carries another name, re-stood
    where its root stands closed), and every desk
    standing in the layer that the statement does not
    name is retired in the act. The population the act
    governs is the layer's desk set as the record
    states it: the roots the assignments name, and the
    open roots of kind ``desk`` standing beside them.
    Returns the manifest — the entries' acts, the
    retirements, and the derivation read back over the
    stated set — so the act's report is the set's state
    after it, not the writes'."""
    entries = [_carry_entry(db, entry, restand=True)
               for entry in record]
    stated = {e["root_worker_id"] for e in entries}
    standing = db.execute(
        "SELECT w.id, w.name FROM workers w"
        " WHERE w.parent_id IS NULL AND ("
        "   w.id IN (SELECT root_worker_id FROM assignments)"
        "   OR (w.kind = 'desk' AND w.standing = 'open'))"
        " ORDER BY w.id").fetchall()
    retired = [
        _retire_desk(db, int(root), name)
        for root, name in standing if int(root) not in stated
    ]
    relations, can_claim = _read_back(db, entries)
    return {
        "act": "assignment-record-reconcile",
        "entries": entries,
        "retired": retired,
        "standing_relations": relations,
        "can_claim": can_claim,
    }
