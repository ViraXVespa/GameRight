from __future__ import annotations

"""**The sweep's crank** (GR #1579, slice 3): the
act that sweeps a due pool. Its ground stands in
the sibling module `verification_sweeps` — the
regression record's home, the sweep
configuration's declaration, the due read. The
crank itself: the pool's standing members grouped
by the door their faces resolve to, each judged
by its door's newest regression record since its
entry — `clean` records the outcome `passed`,
`regressed` records `failed`, through slice 1's
outcome act with the sweep named as recorder; a
member with no record since its entry, or no
door the read can name, stands left standing in
the sweep's tallies, and one sweep row closes
the crank with the pool's per-door summary
standing on it.

An issue's door is a derivation, not a column:
the standing door read (`gameright.core.
statusdoors` — the face's derivation record
judged against the repo's map), computed here
from the facts the layer itself holds — the
issue's mirrored body and the repo's held
documents (`repo_documents`: design/routes.yaml
and design/code-map.md, the design documents the
layer's writer lands). Where a repo's
map does not stand in the layer, the member's
door is unread: the sweep judges no door fact on
an unread map and leaves the member standing.

The crank stands in the write side's form: plain
functions over the caller's connection, the
caller owning the transaction. Its drivers are
the consumer's cycle (domainconsume's sweep
consumer) and a desk's hand through the command,
in the same form.
"""

import json

from . import verification_pools, verifications
from .verification_sweeps import (
    RECORDER, _SWEEP_ROW, sweep_configuration)

_ROUTES_PATH = "design/routes.yaml"
_CODEMAP_PATH = "design/code-map.md"


def _door_map(db, repository_id: int, cache: dict):
    """One repo's door map, built from the facts
    the layer holds — its held routes and code-map
    documents, the design documents the layer's
    writer lands — or None where the map does not
    stand in the layer: its routes document absent
    or unparseable. Cached per crank: a repo's map
    is read once per sweep."""
    if repository_id in cache:
        return cache[repository_id]
    from gameright.core import statusdoors
    from gameright.core.found import parse_routes

    docs = dict(db.execute(
        "SELECT path, body FROM repo_documents"
        " WHERE repository_id = %s"
        " AND path IN (%s, %s)",
        (repository_id, _ROUTES_PATH,
         _CODEMAP_PATH)).fetchall())
    door_map = None
    routes_text = docs.get(_ROUTES_PATH)
    if routes_text is not None:
        routes = parse_routes(routes_text)
        if isinstance(routes, dict) and routes:
            rows_text = docs.get(_CODEMAP_PATH)
            rows = (statusdoors.parse_codemap(rows_text)
                    if rows_text is not None else None)
            door_map = statusdoors.DoorMap(routes, rows)
    cache[repository_id] = door_map
    return door_map


def _member_door(db, member, cache: dict):
    """One pool member's door, in the standing door
    read's form over the layer's held facts: the
    member's mirrored body judged against its
    repo's map. None where the member stands on no
    door the read can name — no map held, no
    record on its face, a record the map does not
    declare, or a declared doorless standing."""
    from gameright.core import statusdoors

    repository_id = int(member[1])
    door_map = _door_map(db, repository_id, cache)
    if door_map is None:
        return None
    row = db.execute(
        "SELECT body FROM issues WHERE id = %s",
        (int(member[0]),)).fetchone()
    body = row[0] if row is not None else ""
    bucket, key, _miss = statusdoors.issue_bucket(
        body or "", door_map)
    return key if bucket == "door" else None


def _door_verdict(db, repository_id: int, door: str,
                  entered_at):
    """The newest regression record for a door at
    or after a member's entry — the record that
    judges the member — or None where the door's
    record carries nothing since the entry."""
    return db.execute(
        "SELECT id, verdict FROM regression_records"
        " WHERE repository_id = %s AND door = %s"
        " AND recorded_at >= %s"
        " ORDER BY recorded_at DESC, id DESC"
        " LIMIT 1",
        (repository_id, door, entered_at)).fetchone()


def crank_pool(db, pool: str, *, by: str = RECORDER):
    """Crank one pool's sweep and read its sweep
    row back as the act's evidence: the pool's
    standing members grouped by their derived
    door, each judged by its door's newest
    regression record since its entry — `clean`
    records `passed`, `regressed` records
    `failed`, through the outcome act with the
    sweep named as recorder; a member with no
    record since its entry, or no door the read
    can name, stands left standing in the sweep's
    tallies. The pool's declared interval is read
    for the row; a pool with no interval declared
    is never cranked, and this act refuses it."""
    if pool not in verification_pools.POOLS:
        raise ValueError(
            f"a pool is one of"
            f" {', '.join(verification_pools.POOLS)},"
            f" and {pool!r} is none of them")
    interval = sweep_configuration(db).get(pool)
    if interval is None:
        raise ValueError(
            f"no interval stands declared for the"
            f" {pool} pool: the sweep configuration"
            f" declares none, and a pool with no"
            f" declared interval is never swept")
    members = verification_pools.pools(db, pool=pool)
    cache: dict = {}
    doors: dict = {}
    passed = failed = standing = unread = 0
    for member in members:
        door = _member_door(db, member, cache)
        if door is None:
            unread += 1
            continue
        summary = doors.setdefault(
            door, {"members": 0, "passed": 0,
                   "failed": 0, "standing": 0})
        summary["members"] += 1
        record = _door_verdict(
            db, int(member[1]), door, member[5])
        if record is None:
            standing += 1
            summary["standing"] += 1
            continue
        outcome = ("passed" if record[1] == "clean"
                   else "failed")
        row = verifications.record_outcome(
            db, int(member[1]), int(member[2]),
            outcome, by=by,
            note=(f"the {pool} sweep: door {door}'s"
                  f" regression record"
                  f" #{int(record[0])} stands"
                  f" {record[1]} since the entry"))
        if row is None:
            # The member's entry took its outcome
            # from another act standing in the same
            # crank (a second pool's sweep of an
            # issue standing in both): this crank
            # wrote nothing for it.
            standing += 1
            summary["standing"] += 1
            continue
        if outcome == "passed":
            passed += 1
            summary["passed"] += 1
        else:
            failed += 1
            summary["failed"] += 1
    row = db.execute(
        "INSERT INTO verification_sweeps"
        " (pool, interval_seconds, members, passed,"
        " failed, standing, unread, doors)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
        " RETURNING id",
        (pool, interval, len(members), passed,
         failed, standing, unread,
         json.dumps(doors, sort_keys=True))).fetchone()
    return db.execute(
        _SWEEP_ROW + " WHERE id = %s",
        (row[0],)).fetchone()


def crank_due(db, *, by: str = RECORDER) -> list:
    """Crank every pool standing due at the asking
    and return their sweep rows: the crank's whole
    act, in the consumer's cycle form and the
    command's hand form alike. No pool due — the
    configuration declaring none, or every declared
    pool inside its interval — returns empty: a
    crank over nothing writes nothing."""
    from .verification_sweeps import due_pools

    return [crank_pool(db, pool, by=by)
            for pool in due_pools(db)]
