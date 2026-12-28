"""The worktree pool's fill, on the domain layer
(GR #1958): GR #1731's prepare, release, and cycle
acts, re-homed from the journal form onto the domain
tables — the adoption GR #1506's record named.

The seam the cutover left: the draw stands domain-form
(``domainassign.assign_next`` takes the next ``prepped``
row of ``worktree_queue``) and the write side's bridge
stands (``domainwrite.worktree_movement``) — but the
fill existed only in the journal form, so nothing could
prep a row for the draw. This module is the fill:
git substrate's verified acts (``worktreepool``'s
``WorktreeOps``), each movement written through the
bridge. A tree whose reset cannot be verified is
quarantined — removed, its row spent.
The cycle reaps takes whose Job stands finished; a
take whose Job stands open under a finished worker is
the reconciler's stranded class, its tree adopted by
the next prepare. The assignment is the draw's act,
not this module's; no lease stands on a tree. The
journal actor this replaces (``worktreepool.Pool``)
retired in the #1958 crossing.

The fill's standing, restated at GR #2246's
correction (2026-12-27): the pool stood live on
GR #2137's registration and was taken zero times in
eight hours — not for want of stock but for want of
the binding act, a prepared tree becoming a course's
tree. Step 4 of the stoppage course misread that
absence as the design and retired the fill in this
module; the Author's correction reversed the
retirement the same day. What stands: the fill
preps the pool, the dispatch takes a prepped tree
and binds it to its course in the act
(``gameright.signal.domaindispatch``), the draw
takes what stands, and the cycle refills behind
every take.
"""



from __future__ import annotations

from pathlib import Path

from .domainwrite import DomainWriter
from .worktreepool import (
    PoolChange, PoolConfig, PoolRefusal, WorktreeOps,
)

__all__ = ["DomainPool", "read_queue"]


def _split_repo(repo: str) -> tuple[str, str]:
    owner, _, name = str(repo).partition("/")
    return owner, name


def read_queue(db, repo: str) -> list[dict]:
    """The repo's standing worktree_queue rows (state
    ``prepped`` or ``taken``; ``spent`` rows are history),
    with the holding worker's name and its Job's finish
    where they stand."""
    owner, name = _split_repo(repo)
    rows = db.execute(
        "SELECT q.id, q.name, q.path, q.state, q.job_id,"
        " q.prepped_at, q.taken_at, w.name,"
        " wr.finished_at"
        " FROM worktree_queue q"
        " JOIN repositories r ON r.id = q.repository_id"
        " LEFT JOIN work_records wr ON wr.id = q.job_id"
        " LEFT JOIN workers w ON w.id = wr.worker_id"
        " WHERE r.owner = %s AND r.name = %s"
        " AND q.state IN ('prepped', 'taken')"
        " ORDER BY q.path, q.prepped_at",
        (owner, name),
    ).fetchall()
    return [
        {
            "id": int(r[0]),
            "repo": repo,
            "name": str(r[1]),
            "path": str(r[2]),
            "state": str(r[3]),
            "job_id": int(r[4]) if r[4] is not None else None,
            "prepped_at": r[5],
            "taken_at": r[6],
            "worker": str(r[7] or ""),
            "job_finished": r[8] is not None,
        }
        for r in rows
    ]


class DomainPool:
    """The pool's fill over one domain database: its
    acts run the git substrate, verify their result, and
    write what stands through the bridge — the queue
    rows are the record, and the draw reads them."""

    def __init__(self, config: PoolConfig, db):
        self.config = config
        self.db = db
        self.writer = DomainWriter(db)

    # -- the record's side

    def _movement(self, action: str, repo: str, path: str,
                  *, worker: str = "", base: str = "",
                  at: float) -> None:
        self.writer.worktree_movement(PoolChange(
            action=action, repo=repo, path=path,
            worker=worker, base=base, at=at))

    def state(self, repo: str) -> list[dict]:
        return read_queue(self.db, repo)

    def _standing(self, repo: str) -> dict[str, dict]:
        """Standing rows by path: at most one stands per
        tree — a ``taken`` row outranks a ``prepped`` one
        where history left both."""
        by_path: dict[str, dict] = {}
        for row in self.state(repo):
            held = by_path.get(row["path"])
            if held is None or row["state"] == "taken":
                by_path[row["path"]] = row
        return by_path

    # -- the acts

    def prepare(self, repo: str, now: float) -> list[dict]:
        """Stand the repo's pool at its configured size:
        adopt the pool trees git's registry already holds
        (sync each, write it), create the missing,
        quarantine any whose sync cannot be verified.
        Returns the acts taken."""
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        acts: list[dict] = []
        if not ops.fetch():
            raise PoolRefusal(
                f"the fetch of {repo}'s origin failed: the "
                f"pool does not prepare trees against refs "
                f"it could not refresh")
        base = ops.main_head()
        standing = self._standing(repo)
        on_disk = ops.pool_trees()
        for path in on_disk:
            row = standing.get(path)
            if row is not None and row["state"] == "taken":
                continue  # a held tree is not the pool's to reset
            if ops.sync(path):
                self._movement("prepared", repo, path,
                               base=base, at=now)
                acts.append({"action": "prepared",
                             "path": path, "base": base})
            else:
                ops.remove_tree(path)
                self._movement("quarantined", repo, path,
                               at=now)
                acts.append({"action": "quarantined",
                             "path": path})
        standing = self._standing(repo)
        free = sum(1 for row in standing.values()
                   if row["state"] == "prepped")
        n = 0
        while free < pool.size:
            n += 1
            path = str(Path(pool.pool_root) / f"pool-{n}")
            if path in standing or path in on_disk:
                continue
            if not ops.add_tree(path, "origin/main"):
                raise PoolRefusal(
                    f"git would not add the pool tree at "
                    f"{path}: the pool stands short of "
                    f"its configured size")
            if ops.sync(path):
                self._movement("prepared", repo, path,
                               base=base, at=now)
                acts.append({"action": "prepared",
                             "path": path, "base": base})
                standing[path] = {
                    "repo": repo, "name": Path(path).name,
                    "path": path, "state": "prepped",
                    "job_id": None, "prepped_at": None,
                    "taken_at": None, "worker": "",
                    "job_finished": False,
                }
                free += 1
            else:
                ops.remove_tree(path)
                self._movement("quarantined", repo, path,
                               at=now)
                acts.append({"action": "quarantined",
                             "path": path})
                break
        return acts

    def release(self, repo: str, now: float, *,
                worker: str = "", path: str = "") -> dict:
        """Return a taken tree to the pool: the reset act
        — the seat's branch deleted, the tree cleaned and
        back at origin/main, verified — its taken row
        retired and a fresh prepped row standing. A tree
        whose reset cannot be verified is quarantined
        instead, and the refusal names it."""
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        held = [row for row in self._standing(repo).values()
                if row["state"] == "taken"]
        if path:
            held = [row for row in held
                    if row["path"] == path]
        if worker:
            held = [row for row in held
                    if row["worker"] == worker]
        if not held:
            raise PoolRefusal(
                f"no taken tree in {repo}'s pool matches: "
                f"the release names the tree or the worker "
                f"holding it, and the queue holds no such "
                f"take")
        row = held[0]
        path = row["path"]
        holder = row["worker"]
        branch = (ops.current_branch(path)
                  if Path(path).exists() else "")
        if not Path(path).exists() or not ops.sync(path):
            ops.remove_tree(path)
            self._movement("quarantined", repo, path,
                           worker=holder, at=now)
            raise PoolRefusal(
                f"the tree at {path} could not be reset "
                f"and verified: it stands quarantined, "
                f"out of the pool, and no release stands "
                f"for it")
        if branch:
            ops.delete_branch(branch)
        self._movement("released", repo, path,
                       worker=holder, at=now)
        self._movement("prepared", repo, path,
                       base=ops.main_head(), at=now)
        return {"action": "released", "repo": repo,
                "path": path, "worker": holder}

    def cycle(self, repo: str, now: float) -> dict:
        """One pool cycle: reap the takes whose Job stands
        finished by the release act, then stand the pool
        back at its configured size — the act the
        deployment's runner stands on its interval."""
        # The pool's standing connection carries its
        # name (GR #1692, domainconn's form): the
        # cycle is the standing form's act — the
        # runner stands on it, the command acts read
        # state and never cycle — so the naming
        # stands here, only where the name does not
        # already.
        from .domainconn import connection_name, name_connection

        if connection_name(self.db) != "pool":
            name_connection(self.db, "pool")
        self.config.repo(repo)
        reaped: list[dict] = []
        refused: list[dict] = []
        for row in self.state(repo):
            if row["state"] == "taken" and row["job_finished"]:
                try:
                    reaped.append(self.release(
                        repo, now, path=row["path"]))
                except PoolRefusal as refusal:
                    refused.append({"path": row["path"],
                                    "refusal": str(refusal)})
        prepared = self.prepare(repo, now)
        return {
            "repo": repo, "reaped": reaped,
            "refused": refused, "prepared": prepared,
            "standing": self.state(repo),
        }
