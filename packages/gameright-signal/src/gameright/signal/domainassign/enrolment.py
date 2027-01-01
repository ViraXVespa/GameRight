from __future__ import annotations

"""The desk enrolment carry-in (GR #3074): the
deployment's stated configuration — desk-parent
links, parent modes, opt-ins, exclusions — carried
into the enrolment records, and the assignment
record reconciled to the derived enrolled set.

The shape is the SQL Design desk's verdict on
GR #3074, and its first discipline is the split
the shape exists to make: **registration and
enrolment are different facts**. The records this
act writes are registrations and their companions
— a desk's link to its parent surface, a parent's
mode, a desk's opt-in, a desk's exclusion — each an
append-only row in the enrolment record's manner
(GR #2851), deduped by its source key so a re-run
of the act appends nothing that already stands.
Enrolment itself is written nowhere: the read
layer derives it (``standing_enrolled_desks``)
from the parent's standing enrolment, the parent's
mode — a parent with no mode row reading as
``opt-in``, the default carried by absence — the
desk's opt-in where the mode is opt-in, and the
exclusions, which override both modes and lift by
their own rows.

The reconcile that follows reads that derivation
back and stands the assignment record on it: an
enrolled desk's entry is carried in whole (the
assignment record's own act, under the
declaration's authority); a registered desk that
does not derive enrolled stands its root — the
registration stands — and carries no entry, its
standing entries removed; a desk standing in the
layer that the declaration no longer registers is
retired whole, in the assignment record's own
retirement form. What the declaration's silence
lifts is only what the declaration itself stood:
a link, opt-in, or exclusion another source stood
is that source's to withdraw, and this act leaves
it standing.
"""

from dataclasses import dataclass

from .record import (
    AssignmentRecordError, _carry_entry, _read_back,
    _retire_desk, _root_named,
)

_MODES = ("opt-in", "automatic")


@dataclass(frozen=True)
class DeskLink:
    """One desk's registration as the declaration
    states it: the desk's name and the key of the
    surface it stands under."""

    desk: str
    parent: str


@dataclass(frozen=True)
class EnrolmentDeclaration:
    """The enrolment configuration a deployment's
    declaration states: the desks' links, the
    parents' modes (a parent the mapping does not
    name carries no mode row and reads as the
    default), the desks stated opted in, and the
    exclusions stated, each with its reason."""

    links: tuple[DeskLink, ...] = ()
    modes: tuple[tuple[str, str], ...] = ()
    opt_ins: tuple[str, ...] = ()
    exclusions: tuple[tuple[str, str], ...] = ()


def enrolment_for(desks, parent_modes=None,
                  desk_exclusions=None) -> EnrolmentDeclaration:
    """The enrolment declaration a deployment's
    desk declaration states (GR #3074): a desk
    entry carrying ``parent`` states the desk's
    link (an entry carrying none registers the
    desk nowhere — the safe default, the desk
    derives nothing); an entry carrying
    ``opted_in`` states the desk's opt-in. The
    parents' modes ride the declaration's own
    ``parent_modes`` mapping (parent surface key
    -> mode), and its exclusions the
    ``desk_exclusions`` list (each a mapping
    carrying ``desk`` — or ``name`` — and its
    ``reason``). A stated mode outside the checked
    vocabulary is refused here, in plain words,
    before any row is written."""
    links = []
    opt_ins = []
    for entry in desks:
        if not isinstance(entry, dict):
            raise AssignmentRecordError(
                f"the desk declaration states each desk as a "
                f"mapping; {entry!r} is not one")
        name = str(entry.get("name") or "").strip()
        if not name:
            raise AssignmentRecordError(
                "the desk declaration names every desk; an "
                "entry carries no name")
        parent = entry.get("parent")
        if parent is not None:
            links.append(DeskLink(
                desk=name, parent=str(parent)))
        if entry.get("opted_in"):
            opt_ins.append(name)
    modes = []
    for parent, mode in dict(parent_modes or {}).items():
        mode = str(mode)
        if mode not in _MODES:
            raise AssignmentRecordError(
                f"the declaration states the mode {mode!r} for "
                f"{parent}; a parent's mode is opt-in or "
                f"automatic — no third mode stands")
        modes.append((str(parent), mode))
    exclusions = []
    for entry in desk_exclusions or ():
        if not isinstance(entry, dict):
            raise AssignmentRecordError(
                f"the exclusion declaration states each "
                f"exclusion as a mapping; {entry!r} is not one")
        desk = str(entry.get("desk") or entry.get("name")
                   or "").strip()
        if not desk:
            raise AssignmentRecordError(
                "the exclusion declaration names the desk it "
                "holds out; an entry carries no desk")
        exclusions.append((desk, str(entry.get("reason") or "")))
    return EnrolmentDeclaration(
        links=tuple(links), modes=tuple(modes),
        opt_ins=tuple(opt_ins), exclusions=tuple(exclusions))


def _append(db, table, columns, values, source_key) -> bool:
    """One record row, appended where its source key
    does not already stand: the carry-in's
    idempotence, in the enrolment record's own form.
    Returns whether the row landed."""
    cursor = db.execute(
        f"INSERT INTO {table} ({', '.join(columns)}, source_key)"
        f" VALUES ({', '.join(['%s'] * len(values))}, %s)"
        " ON CONFLICT (source_key) DO NOTHING",
        (*values, source_key))
    return cursor.rowcount > 0


def _standing(db, table, key_column):
    """The latest row per key over an append-only
    record: {key: (id, standing, source)} — the
    derivation's own read, shared by the carry-in's
    reconciliation of what its source stood before."""
    rows = db.execute(
        f"SELECT DISTINCT ON ({key_column}) {key_column}, id,"
        f" standing, source FROM {table}"
        f" ORDER BY {key_column}, stated_at DESC, id DESC"
    ).fetchall()
    return {row[0]: (int(row[1]), row[2], row[3]) for row in rows}


def _standing_links(db):
    """The desk-parent record's standing rows:
    {desk: (id, standing, parent_surface, source)}
    — the link's parent rides the read because a
    withdrawal restates the link it closes."""
    rows = db.execute(
        "SELECT DISTINCT ON (desk_name) desk_name, id,"
        " standing, parent_surface, source FROM desk_parents"
        " ORDER BY desk_name, stated_at DESC, id DESC"
    ).fetchall()
    return {
        row[0]: (int(row[1]), row[2], row[3], row[4])
        for row in rows}


def carry_enrolment(db, declaration: EnrolmentDeclaration,
                    source: str = "declaration") -> dict:
    """Carry the enrolment configuration into the
    records, in the caller's transaction: each
    stated fact appended under its source key, and
    the facts this same source stood before that
    the statement no longer states closed by their
    own rows — a link withdrawn, an opt-in
    withdrawn, an exclusion lifted. Facts another
    source stood are left standing. Returns the
    manifest: the rows appended, by record, so the
    act's report is the record's state after it."""
    appended = {"links": 0, "modes": 0, "opt_ins": 0,
                "exclusions": 0, "closed": 0}
    stated_links = {(link.desk, link.parent)
                    for link in declaration.links}
    for link in declaration.links:
        if _append(
                db, "desk_parents",
                ("desk_name", "parent_surface", "standing",
                 "source"),
                (link.desk, link.parent, "stated", source),
                f"{source}:link:{link.desk}:{link.parent}"):
            appended["links"] += 1
    standing_links = _standing_links(db)
    for desk, (row_id, standing, parent, row_source) \
            in standing_links.items():
        if standing != "stated" or row_source != source:
            continue
        if (desk, parent) not in stated_links:
            if _append(
                    db, "desk_parents",
                    ("desk_name", "parent_surface", "standing",
                     "source"),
                    (desk, parent, "withdrawn", source),
                    f"{source}:link-withdrawn:{desk}:{row_id}"):
                appended["closed"] += 1
    for parent, mode in declaration.modes:
        if _append(
                db, "desk_parent_modes",
                ("parent_surface", "mode", "source"),
                (parent, mode, source),
                f"{source}:mode:{parent}:{mode}"):
            appended["modes"] += 1
    for desk in declaration.opt_ins:
        if _append(
                db, "desk_opt_ins",
                ("desk_name", "standing", "source"),
                (desk, "opted-in", source),
                f"{source}:opt-in:{desk}"):
            appended["opt_ins"] += 1
    standing_opt_ins = _standing(db, "desk_opt_ins", "desk_name")
    for desk, (row_id, standing, row_source) \
            in standing_opt_ins.items():
        if standing != "opted-in" or desk in declaration.opt_ins:
            continue
        if row_source != source:
            continue
        if _append(
                db, "desk_opt_ins",
                ("desk_name", "standing", "source"),
                (desk, "withdrawn", source),
                f"{source}:opt-in-withdrawn:{desk}:{row_id}"):
            appended["closed"] += 1
    for desk, reason in declaration.exclusions:
        if _append(
                db, "desk_exclusions",
                ("desk_name", "standing", "reason", "source"),
                (desk, "excluded", reason, source),
                f"{source}:exclusion:{desk}:{reason}"):
            appended["exclusions"] += 1
    standing_exclusions = _standing(
        db, "desk_exclusions", "desk_name")
    stated_exclusions = {desk for desk, _ in declaration.exclusions}
    for desk, (row_id, standing, row_source) \
            in standing_exclusions.items():
        if standing != "excluded" or desk in stated_exclusions:
            continue
        if row_source != source:
            continue
        if _append(
                db, "desk_exclusions",
                ("desk_name", "standing", "reason", "source"),
                (desk, "lifted", "", source),
                f"{source}:exclusion-lift:{desk}:{row_id}"):
            appended["closed"] += 1
    return {"act": "enrolment-carry-in", "appended": appended}


def _stand_root(db, desk: str) -> int:
    """A registered desk's root row: the desk row
    standing under the desk's name, stood where none
    stands and re-stood open where a closed root
    stands — the registration's presence in the
    workers table, as the assignment record's own
    root form stands it. No assignment entry rides
    this act: the entry is the enrolled set's, and
    stands in the reconcile below."""
    named = _root_named(db, desk)
    if named is None:
        return int(db.execute(
            "INSERT INTO workers (name, kind, standing)"
            " VALUES (%s, 'desk', 'open') RETURNING id",
            (desk,)).fetchone()[0])
    root, standing = named
    if standing != "open":
        db.execute(
            "UPDATE workers SET standing = 'open' WHERE id = %s",
            (root,))
    return root


def _remove_entries(db, root: int, name: str) -> dict:
    """A registered desk that does not derive
    enrolled: its assignment entries are removed —
    the schema's closing trigger carries each into
    the history twin — and its root stands. What
    ends is the desk's assignment standing, not its
    registration."""
    removed = db.execute(
        "DELETE FROM assignments WHERE root_worker_id = %s"
        " RETURNING id",
        (root,)).fetchall()
    return {
        "desk": name, "root_worker_id": root,
        "act": "held-out", "entries_removed": len(removed),
    }


def reconcile_desks(db, assignments, declaration: EnrolmentDeclaration,
                    source: str = "declaration") -> dict:
    """Stand the deployment's desk set on the
    derivation (GR #3074), in the caller's
    transaction: the enrolment configuration is
    carried in first (:func:`carry_enrolment`),
    the derived enrolled set is read back from the
    read layer's derivation, and the assignment
    record is stood on it — an enrolled desk's
    entry carried in whole under the declaration's
    authority (the assignment record's act, restand
    form); a registered desk outside the derived
    set stands its root and carries no entry; a
    desk standing in the layer that the declaration
    does not register is retired whole. The
    population the retirement governs is the
    assignment record's standing one: the roots the
    assignments name, and the open roots of kind
    ``desk`` standing beside them. Returns the
    manifest — the enrolment carry-in's account,
    the entries' acts, the held-out desks, the
    retirements, and the derivation read back over
    the enrolled set — so the act's report is the
    set's state after it, not the writes'."""
    carry = carry_enrolment(db, declaration, source=source)
    enrolled = {
        row[0] for row in db.execute(
            "SELECT desk_name FROM standing_enrolled_desks"
        ).fetchall()}
    registered = {link.desk for link in declaration.links}
    by_desk = {entry.desk: entry for entry in assignments}
    entries = []
    held_out = []
    for desk in by_desk:
        if desk in enrolled:
            entries.append(_carry_entry(
                db, by_desk[desk], restand=True))
        elif desk in registered:
            root = _stand_root(db, desk)
            held_out.append(_remove_entries(db, root, desk))
        # A desk the declaration names in its
        # assignment record but registers nowhere
        # derives nothing and stands no entry: the
        # safe default, stated in the manifest.
        else:
            held_out.append({
                "desk": desk, "root_worker_id": None,
                "act": "unregistered", "entries_removed": 0,
            })
    stated_roots = {
        e["root_worker_id"] for e in entries
        if e["root_worker_id"] is not None}
    stated_roots.update(
        h["root_worker_id"] for h in held_out
        if h["root_worker_id"] is not None)
    standing = db.execute(
        "SELECT w.id, w.name FROM workers w"
        " WHERE w.parent_id IS NULL AND ("
        "   w.id IN (SELECT root_worker_id FROM assignments)"
        "   OR (w.kind = 'desk' AND w.standing = 'open'))"
        " ORDER BY w.id").fetchall()
    retired = [
        _retire_desk(db, int(root), name)
        for root, name in standing
        if int(root) not in stated_roots
    ]
    relations, can_claim = _read_back(db, entries)
    return {
        "act": "desk-enrolment-reconcile",
        "enrolment": carry,
        "entries": entries,
        "held_out": held_out,
        "retired": retired,
        "standing_relations": relations,
        "can_claim": can_claim,
    }
