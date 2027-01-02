"""The live suite's reads: assertions only, over the
standing views and the notices record, plus the page's
own read (/state). Nothing in this module writes.

A leg verifies its outcome where the outcome lives: the
notice standing in the record (channel, payload, moment),
the standing view's row, the delivery in the outbox, the
page's prepared state carrying the specimen. Polling here
is the suite's own verification wait against a stated
bound — the layer's consumers never poll; the suite is a
run, and a run waits for its outcomes to stand or fails
in plain words at its bound.
"""
from __future__ import annotations

import http.client
import json
import time
import urllib.request

from gameright.core import surfacecredential


def channel_census(db) -> dict[str, int]:
    """Every channel standing in the notices record, both
    schemas, with its firing count — the census the run's
    legs are derived from, read at the run, never
    hard-coded."""
    census: dict[str, int] = {}
    for schema in ("public", "design"):
        for channel, count in db.execute(
            f"SELECT channel, count(*) FROM {schema}.notices"
            " GROUP BY channel"
        ).fetchall():
            census[str(channel)] = census.get(str(channel), 0) + int(count)
    return census


def notice_head(db, schema: str) -> int:
    """The notices record's head id in one schema — a leg
    reads its firings from the head it stood at."""
    row = db.execute(
        f"SELECT coalesce(max(id), 0) FROM {schema}.notices"
    ).fetchone()
    return int(row[0])


def payload_fields(payload) -> dict:
    """A notice payload as its field mapping. Payloads
    stand in the record in more than one rendering (a
    jsonb value reads back as a mapping; a composed text
    payload parses as JSON); a leg matches on the fields,
    never on a rendering's spacing — the run of
    20270101-203755 waited out three legs' bounds against
    needles whose spacing the record never carried."""
    if isinstance(payload, dict):
        return payload
    try:
        parsed = json.loads(str(payload))
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def wait_notice(db, schema: str, channel: str, after_id: int,
                match=None, fields: dict | None = None,
                bound: float = 300.0, pace: float = 2.0):
    """Poll one schema's notices record for a firing on a
    channel past `after_id` whose payload the matcher
    accepts (a payload substring, a field mapping the
    parsed payload must carry, or None for any firing).
    Returns the row (id, channel, payload, fired_at) or
    None at the bound."""
    deadline = time.monotonic() + bound
    while True:
        rows = db.execute(
            f"SELECT id, channel, payload, fired_at FROM {schema}.notices"
            " WHERE id > %s AND channel = %s ORDER BY id",
            (after_id, channel),
        ).fetchall()
        for row in rows:
            if fields is not None:
                carried = payload_fields(row[2])
                if all(carried.get(k) == v for k, v in fields.items()):
                    return row
            elif match is None or match in str(row[2]):
                return row
        if time.monotonic() >= deadline:
            return None
        time.sleep(pace)


def wait_for(predicate, bound: float = 300.0, pace: float = 2.0):
    """Poll a zero-argument predicate until it returns a
    truthy value or the bound passes; returns the value
    or None."""
    deadline = time.monotonic() + bound
    while True:
        value = predicate()
        if value:
            return value
        if time.monotonic() >= deadline:
            return None
        time.sleep(pace)


def worker_standing(db, name: str):
    """One worker's standing row (name, standing,
    assignment_steps), or None."""
    return db.execute(
        "SELECT name, standing, assignment_steps FROM standing_workers"
        " WHERE name = %s",
        (name,),
    ).fetchone()


def issue_claim(db, repo: str, number: int):
    """The claim standing on one issue: the holding
    worker's name, or None where no hold stands. The
    repositories table keys a repo by its owner and
    name parts; the run's repo stands in full form and
    splits at the join."""
    owner, _, name = repo.partition("/")
    row = db.execute(
        "SELECT w.name FROM issues i"
        " JOIN repositories r ON r.id = i.repository_id"
        " LEFT JOIN workers w ON w.id = i.claimed_by"
        " WHERE r.owner = %s AND r.name = %s AND i.number = %s",
        (owner, name, number),
    ).fetchone()
    return row[0] if row and row[0] else None


def issue_standing(db, repo: str, number: int):
    """One issue's standing in the layer: its state,
    or None where the layer holds no row for it yet.
    The repositories table keys a repo by its owner
    and name parts; the run's repo stands in full
    form and splits at the join."""
    owner, _, name = repo.partition("/")
    row = db.execute(
        "SELECT i.state FROM issues i"
        " JOIN repositories r ON r.id = i.repository_id"
        " WHERE r.owner = %s AND r.name = %s AND i.number = %s",
        (owner, name, number),
    ).fetchone()
    return row[0] if row else None


def wake_entries_for(db, repo: str, number: int, kind: str):
    """Wake entries of one kind naming one issue."""
    return db.execute(
        "SELECT id, kind, subject, disposition FROM standing_wake_entries"
        " WHERE kind = %s AND issue_ref = %s",
        (kind, f"{repo}#{number}"),
    ).fetchall()


def relay_entry(db, entry_id: int):
    return db.execute(
        "SELECT id, answer, answered_by FROM standing_relay_entries"
        " WHERE id = %s",
        (entry_id,),
    ).fetchone()


def deliveries_for(db, kind: str, match: str, after_id: int):
    """Deliveries of one kind whose summary carries the
    match text, past a head id."""
    return db.execute(
        "SELECT id, kind, desk, summary FROM deliveries"
        " WHERE id > %s AND kind = %s AND summary LIKE %s"
        " ORDER BY id",
        (after_id, kind, f"%{match}%"),
    ).fetchall()


def delivery_head(db) -> int:
    row = db.execute("SELECT coalesce(max(id), 0) FROM deliveries").fetchone()
    return int(row[0])


def trigger_row(db, name: str):
    return db.execute(
        "SELECT id, name, config, last_success_at FROM triggers"
        " WHERE name = %s",
        (name,),
    ).fetchone()


def queue_row(db, course: str):
    """A course's taken worktree_queue row (id, name,
    path, role, job_phase, ready, in_use, worker), keyed
    by the course's name as the binding re-keys it, or
    None."""
    return db.execute(
        "SELECT id, name, path, role, job_phase, ready, in_use, worker"
        " FROM worktree_queue"
        " WHERE name = %s AND state = 'taken'"
        " ORDER BY taken_at DESC LIMIT 1",
        (course,),
    ).fetchone()


def role_units(db) -> dict[str, list[str]]:
    """The corpus's declared roles with their unit sets,
    from the routes family's typed rows (GR #3063) — the
    queue leg derives its phases from the standing
    declaration, never a hard-coded pair."""
    roles: dict[str, list[str]] = {}
    for role, unit in db.execute(
        "SELECT role, unit FROM design.routes_worktree_role_units"
        " ORDER BY role, unit"
    ).fetchall():
        roles.setdefault(str(role), []).append(str(unit))
    return roles


def routing_roles(db, routing: str) -> list[str]:
    """A routing's roles in step order, from the routes
    family's typed rows."""
    return [
        str(r[0]) for r in db.execute(
            "SELECT role, min(ordinal) FROM"
            " design.routes_worktree_routing_steps"
            " WHERE routing = %s GROUP BY role ORDER BY 2",
            (routing,),
        ).fetchall()
    ]


def conditions_digest(db) -> list:
    """The standing conditions' names and grounds — the
    layer's pictured state, read at the run's open and
    close for its closing account."""
    return db.execute(
        "SELECT condition, key FROM standing_conditions"
        " ORDER BY condition, key"
    ).fetchall()


def fetch_state(serve_url: str, timeout: float = 30.0) -> dict:
    """The page's own read: the serve's /state document,
    fetched whole. The suite judges the page by what the
    page's surface carries, never by a private read of
    the tables behind it. The fetch travels the route
    the serve's readers stand on (surfacecredential: the
    tailnet carriage where this machine's environment
    names it — the public funnel's carriage through
    the general egress closed mid-body on this
    document, GR #3112). The fetch retries twice on a
    truncated read, for a transient failure on any
    route; a body that still does not arrive whole
    raises, and the leg carrying the read fails on
    the evidence."""
    url = serve_url.rstrip("/") + "/state"
    failure: Exception | None = None
    for _attempt in range(3):
        try:
            with surfacecredential.opener_for(url)(url, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (http.client.IncompleteRead, ConnectionError,
                TimeoutError) as exc:
            failure = exc
    raise RuntimeError(
        f"the /state read did not arrive whole in 3 attempts:"
        f" {failure}"
    ) from failure


def state_carries(state: dict, needle: str) -> bool:
    """Whether a name stands anywhere in the /state
    document's text — the specimen visible on the page's
    prepared state."""
    return needle in json.dumps(state)
