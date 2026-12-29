from __future__ import annotations
from dataclasses import dataclass, field
from ..statevocabulary import norm_type


PREPARED = "worktree.prepared"


ASSIGNED = "worktree.assigned"


RELEASED = "worktree.released"


QUARANTINED = "worktree.quarantined"


_KIND_ACTIONS = {
    "worktree prepared": "prepared",
    "worktree assigned": "assigned",
    "worktree released": "released",
    "worktree quarantined": "quarantined",
}


#: The assignment lease's default: the claims system's
#: own two hours (GR #1460), sweep-proven there.
DEFAULT_LEASE_SECONDS = 7200.0


#: The pool's standing size per repo unless configured:
#: two prepared trees — one to hand out, one standing
#: ready behind it.
DEFAULT_POOL_SIZE = 2


@dataclass(frozen=True)
class PoolChange:
    """One pool movement an envelope effects: a tree
    prepared, assigned, released, or quarantined, at
    the moment and seq of the event that stated it."""

    action: str  # "prepared" | "assigned" | "released" | "quarantined"
    repo: str
    path: str
    branch: str = ""
    worker: str = ""
    desk: str = ""
    door: str = ""
    role: str = ""
    merge_beneath: bool = False
    routing: str = ""
    base: str = ""
    at: float = 0.0
    expires_at: float = 0.0
    seq: int = 0

    def as_dict(self) -> dict:
        return {
            "action": self.action,
            "repo": self.repo,
            "path": self.path,
            "branch": self.branch,
            "worker": self.worker,
            "desk": self.desk,
            "door": self.door,
            "role": self.role,
            "merge_beneath": self.merge_beneath,
            "routing": self.routing,
            "base": self.base,
            "at": self.at,
            "expires_at": self.expires_at,
            "seq": self.seq,
        }


def pool_change(event: dict) -> PoolChange | None:
    """The pool movement one envelope effects, or None.

    Pure over the envelope dict: the same rules judge
    an event at append, at prime, and in a fold, so
    the three derivations are one derivation. An event
    effects a movement only when it names its tree
    (the refs' worktree path) and its repo.
    """
    action = _KIND_ACTIONS.get(norm_type(event.get("type")))
    if action is None:
        return None
    refs = event.get("refs") or {}
    path = str(refs.get("worktree") or "")
    repo = str(event.get("repo") or refs.get("repo") or "")
    if not path or not repo:
        return None
    at = event.get("occurred_at")
    expires = refs.get("expires_at")
    return PoolChange(
        action=action,
        repo=repo,
        path=path,
        branch=str(refs.get("branch") or ""),
        worker=str(event.get("worker") or ""),
        desk=str(event.get("sub_contact") or ""),
        door=str(refs.get("door") or ""),
        base=str(refs.get("base") or ""),
        at=float(at) if isinstance(at, (int, float)) else 0.0,
        expires_at=(float(expires)
                    if isinstance(expires, (int, float)) else 0.0),
    )


def apply_pool_change(c, change: PoolChange, seq: int) -> bool:
    """Apply one change to the standing_worktrees rows,
    in the caller's transaction (``c`` is the standing
    projection's DB shim). Returns whether standing
    changed.

    A prepared tree stands free unless a live
    assignment holds it — preparation never frees a
    held tree. An assignment takes a free tree; over
    another worker's live assignment it leaves the
    row — the first live hold stands, and the
    collision stands in the log. A release frees the
    tree its holder returns (a release naming no
    worker frees the tree it names: the reaper's
    release of an expired lease names the tree, and
    the lease's expiry is its authority). A quarantine
    strikes the row: the tree leaves the pool's record
    entirely.
    """
    row = c.one(
        "SELECT worker FROM standing_worktrees"
        " WHERE repo = ? AND path = ?",
        (change.repo, change.path),
    )
    if change.action == "prepared":
        if row is not None and str(row[0] or ""):
            return False
        c.exec(
            "INSERT INTO standing_worktrees"
            " (repo, path, branch, worker, desk, door, base,"
            " prepared_at, assigned_at, expires_at, seq)"
            " VALUES (?, ?, '', '', '', '', ?, ?, 0, 0, ?)"
            " ON CONFLICT (repo, path) DO UPDATE SET"
            " base = excluded.base,"
            " prepared_at = excluded.prepared_at,"
            " seq = excluded.seq",
            (change.repo, change.path, change.base,
             change.at, int(seq)),
        )
        return True
    if change.action == "assigned":
        if row is not None and str(row[0] or "") \
                and str(row[0]) != change.worker:
            return False
        c.exec(
            "INSERT INTO standing_worktrees"
            " (repo, path, branch, worker, desk, door, base,"
            " prepared_at, assigned_at, expires_at, seq)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)"
            " ON CONFLICT (repo, path) DO UPDATE SET"
            " branch = excluded.branch, worker = excluded.worker,"
            " desk = excluded.desk, door = excluded.door,"
            " assigned_at = excluded.assigned_at,"
            " expires_at = excluded.expires_at,"
            " seq = excluded.seq",
            (
                change.repo, change.path, change.branch,
                change.worker, change.desk, change.door,
                change.base, change.at, change.expires_at,
                int(seq),
            ),
        )
        return True
    if change.action == "released":
        if row is None:
            return False
        if change.worker and str(row[0] or "") != change.worker:
            return False
        c.exec(
            "UPDATE standing_worktrees SET branch = '',"
            " worker = '', desk = '', door = '',"
            " assigned_at = 0, expires_at = 0, seq = ?"
            " WHERE repo = ? AND path = ?",
            (int(seq), change.repo, change.path),
        )
        return True
    if change.action == "quarantined":
        if row is None:
            return False
        c.exec(
            "DELETE FROM standing_worktrees"
            " WHERE repo = ? AND path = ?",
            (change.repo, change.path),
        )
        return True
    return False


def fold_pool(events) -> list[dict]:
    """The standing pool a whole event sequence
    derives, folded in seq order — the derivation as a
    pure read, for a store that stands no projection
    (the JSONL form) and for tests. ``events`` is an
    iterable of (seq, envelope dict) pairs or of
    envelope dicts alone. Returns rows in
    :func:`read_pool`' shape."""
    rows: dict[tuple[str, str], dict] = {}
    for item in events:
        if isinstance(item, tuple):
            seq, event = item
        else:
            seq, event = 0, item
        change = pool_change(event)
        if change is None:
            continue
        key = (change.repo, change.path)
        row = rows.get(key)
        if change.action == "prepared":
            if row is not None and row["worker"]:
                continue
            rows[key] = {
                "repo": change.repo, "path": change.path,
                "branch": "", "worker": "", "desk": "",
                "door": "", "base": change.base,
                "prepared_at": change.at, "assigned_at": 0.0,
                "expires_at": 0.0, "seq": int(seq),
            }
        elif change.action == "assigned":
            if row is not None and row["worker"] \
                    and row["worker"] != change.worker:
                continue
            if row is None:
                row = {
                    "repo": change.repo, "path": change.path,
                    "branch": "", "worker": "", "desk": "",
                    "door": "", "base": change.base,
                    "prepared_at": 0.0, "assigned_at": 0.0,
                    "expires_at": 0.0, "seq": int(seq),
                }
                rows[key] = row
            row.update({
                "branch": change.branch, "worker": change.worker,
                "desk": change.desk, "door": change.door,
                "assigned_at": change.at,
                "expires_at": change.expires_at, "seq": int(seq),
            })
        elif change.action == "released":
            if row is None:
                continue
            if change.worker and row["worker"] != change.worker:
                continue
            row.update({
                "branch": "", "worker": "", "desk": "",
                "door": "", "assigned_at": 0.0,
                "expires_at": 0.0, "seq": int(seq),
            })
        elif change.action == "quarantined":
            rows.pop(key, None)
    return [rows[key] for key in sorted(rows)]


def read_pool(c) -> list[dict]:
    """Every standing worktree row, as dicts — the
    derived read the board's surfaces compose (``c``
    is the standing projection's DB shim over the
    journal's database)."""
    rows = c.all(
        "SELECT repo, path, branch, worker, desk, door, base,"
        " prepared_at, assigned_at, expires_at, seq"
        " FROM standing_worktrees ORDER BY repo, path"
    )
    return [
        {
            "repo": str(r[0]),
            "path": str(r[1]),
            "branch": str(r[2]),
            "worker": str(r[3]),
            "desk": str(r[4]),
            "door": str(r[5]),
            "base": str(r[6]),
            "prepared_at": float(r[7] or 0),
            "assigned_at": float(r[8] or 0),
            "expires_at": float(r[9] or 0),
            "seq": int(r[10]),
        }
        for r in rows
    ]
