from __future__ import annotations
from .. import claiming, worktreepool
from .vocabulary import _DB


def read_claims(db, *, postgres: bool) -> list[dict]:
    """Every standing claim the derivation holds (GR #1729):
    one dict per held issue — repo, number, worker, desk,
    door, taken_at, taken_seq — read off the projection's
    rows, never a fold of the log. The serve's composed
    claims read and the journals' own standing_claims
    stand on this."""
    return claiming.read_claims(_DB(db, postgres))


def read_worktrees(db, *, postgres: bool) -> list[dict]:
    """Every standing worktree the pool's derivation
    holds (GR #1731): one dict per tree — repo, path,
    branch, the holding worker where one stands, its
    desk and door, its base, and its lease's moments —
    read off the projection's rows, never a fold of
    the log and never git's registry."""
    return worktreepool.read_pool(_DB(db, postgres))


def _population(c: _DB) -> tuple[int, int]:
    desks = c.one("SELECT COUNT(*) FROM standing_desks")
    workers = c.one(
        "SELECT COUNT(*) FROM standing_workers WHERE open = 1"
    )
    return int(desks[0]), int(workers[0])
