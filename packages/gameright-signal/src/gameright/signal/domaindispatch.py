"""The dispatch's tree act (GR #2246): on a
``started`` emission naming a course, the seat's tree
stands ready in the act — taken from the worktree
pool where a prepared tree stands, and bound to the
course in the same act.

The design (GR #1731, #1958): per repo the pool
stands prepared worktrees — clean at ``origin/main``,
verified — filled by the pool's cycle
(``gameright.signal.domainpool``) and drawn by the
assignment (``domainassign``). The pool stood live
and was taken zero times in the eight hours after
(GR #2137's charged reads) for one named reason: no
act existed by which a prepared tree became a
course's tree — the house's work binds to
course-named trees on course branches (briefs, start
records, landing acts, cleanup all key on the course
name), and taking a pool tree cost a rename-and-
rebranch dance no act carried, so seats ran the raw
``git worktree add`` the pool existed to pre-empt.
Step 4 of the stoppage course first misread that
absence as the design and retired the pool, born-ing
trees at dispatch instead; the Author's correction
(2026-12-27) reversed the retirement the same day:
the queue was to be implemented, not retired. The
binding act is this module.

The take: the repo's oldest standing ``prepped`` row
whose tree verifies (the pool's first discipline —
the reset act, ``WorktreeOps.sync``; a tree whose
reset cannot be verified is quarantined in the act
and the next row is tried) is moved in git's
registry to the course's path
(``worktrees/<repo>/<course>``), the course's branch
(``seat/<course>``) stands created at the tree's head
and checked out, the result verified (on its branch,
clean), and the binding written through the write
side (``domainwrite.worktree_bound``): in one
transaction the row is re-keyed to the course — its
name the course, its path the course tree's path —
stands ``taken`` with the take stamped, and links
the holding worker's open Job where one stands. At
a first dispatch the Job does not yet — the
emission's own ingestion opens it — and the row
records the take without the link.

Where no prepared tree stands, the dispatch-born
creation is the fallback, named as the fallback:
the course's branch and tree created from
``origin/main`` in one git act, the take written
through the bridge (a prepared movement, then an
assigned one) so the queue row stands ``taken``
under the course's name, and the pool's cycle
refills the stock behind it. The fallback is not
the design; a pool standing empty at a dispatch is
the fill's lag, priced on the queue's own record.

Refusals are plain and final for the act: a failed
fetch (no take against refs the act could not
refresh), the course's branch already standing, the
course's path already standing in git's registry
off its own act, an unverifiable result (the tree
restored to the pool in the act where the act can,
the refusal naming what stands). A tree that stands
already on its own branch, clean, with its row
taken, is the dispatch's own earlier act read back:
the leg names it as standing and returns it.
"""

from __future__ import annotations

import os
from pathlib import Path

from .domainwrite import DomainWriter
from .worktreepool import (
    PoolChange, PoolConfig, WorktreeOps, load_config,
)

__all__ = ["DispatchRefusal", "create_course_tree", "dispatch_dsn"]


class DispatchRefusal(RuntimeError):
    """A dispatch tree act refused, in plain words."""


def dispatch_dsn(deployment: str = "") -> str:
    """The dispatch leg's DSN resolution, in the pool
    command's standing order: a deployment declaring
    the domain layer first, then the domain DSN's
    environment variable. The value is never printed."""
    from .setup import DSN_ENV, load_deployment

    dsn = ""
    if deployment:
        config = load_deployment(deployment)
        if config.get("domain_init"):
            dsn = str(config.get("domain", ""))
    if not dsn:
        dsn = os.environ.get(DSN_ENV, "")
    return dsn


def _resolve_repo(config: PoolConfig, repo: str) -> str:
    """The configured repo key a stated repo resolves
    to: the name as stated, else its short name, else
    the configured key whose short name matches."""
    if repo in config.repos:
        return repo
    short = repo.rpartition("/")[2]
    if short in config.repos:
        return short
    for key in config.repos:
        if key.rpartition("/")[2] == short:
            return key
    raise DispatchRefusal(
        f"no pool shape is configured for {repo!r}: the "
        f"configured repos are "
        f"{', '.join(sorted(config.repos)) or 'none'} — "
        f"the dispatch names a repo with a clone at the "
        f"workspace root")


def create_course_tree(db, *, repo: str, course: str,
                       worker: str, at: float,
                       workspace: str = "",
                       config: PoolConfig | None = None,
                       ) -> dict:
    """The dispatch act: the course's tree stands
    ready — taken from the pool and bound where a
    prepared tree stands, born at the dispatch as the
    fallback where none does — and the queue row
    records the take. Returns what stands: the branch,
    the path, whether the act created the tree or read
    its own earlier act back, and whether the tree
    came from the pool."""
    if config is None:
        root = workspace or str(Path.home() / "workspace")
        config = load_config(None, root)
    key = _resolve_repo(config, repo)
    pool = config.repo(key)
    ops = WorktreeOps(pool)
    branch = f"seat/{course}"
    path = str(Path(pool.pool_root) / course)
    writer = DomainWriter(db)

    def movement(action: str, base: str = "") -> None:
        writer.worktree_movement(PoolChange(
            action=action, repo=key, path=path,
            worker=worker, base=base, at=at))

    standing = _queue_rows(db, path)
    taken = any(r["state"] == "taken" for r in standing)
    if taken and Path(path).exists() \
            and ops.current_branch(path) == branch \
            and ops.clean(path):
        return {"repo": key, "course": course,
                "branch": branch, "path": path,
                "created": False, "took": False}
    if not ops.fetch():
        raise DispatchRefusal(
            f"the fetch of {key}'s origin failed: no "
            f"tree is born against refs the act could "
            f"not refresh")
    base = ops.main_head()
    if path in ops.list_trees() or Path(path).exists():
        raise DispatchRefusal(
            f"the course's tree already stands at {path} "
            f"off this act: it is not on its branch "
            f"{branch} standing clean with its row taken "
            f"— the standing tree is the desk's to read "
            f"before the course is dispatched again")
    if ops.branch_stands(branch):
        raise DispatchRefusal(
            f"the branch {branch} already stands in "
            f"{key}: name the course's own branch, or "
            f"land and delete the standing one first")
    bound = _take_prepped(
        db, writer, ops, key, course, branch, path,
        worker, at)
    if bound is not None:
        return bound
    if not ops.add_tree_on_branch(path, branch, "origin/main"):
        raise DispatchRefusal(
            f"git would not add the course's tree at "
            f"{path} on {branch}: the dispatch stands "
            f"without its tree")
    if ops.current_branch(path) != branch or not ops.clean(path):
        ops.remove_tree(path)
        ops.delete_branch(branch)
        raise DispatchRefusal(
            f"the tree at {path} could not be verified "
            f"on {branch} standing clean: it stands "
            f"removed, and no dispatch stands for it")
    movement("prepared", base=base)
    movement("assigned")
    return {"repo": key, "course": course,
            "branch": branch, "path": path,
            "created": True, "took": False}


def _take_prepped(db, writer: DomainWriter,
                  ops: WorktreeOps, key: str, course: str,
                  branch: str, path: str, worker: str,
                  at: float) -> dict | None:
    """The take: the repo's oldest prepared tree that
    verifies, moved to the course's path, standing on
    the course's branch, its row bound to the course
    in the binding's transaction. Returns the standing
    account, or None where no prepared tree stands to
    take (the caller's fallback). A candidate whose
    reset cannot be verified is quarantined in the act
    and the next is tried; an act that fails after the
    move restores the tree to the pool before it
    refuses."""
    rows = _prepped_rows(db, key)
    for row in rows:
        stock = row["path"]
        if not Path(stock).exists():
            continue  # a row whose tree is gone is the
            # cycle's ground, not this act's take
        if not ops.sync(stock):
            ops.remove_tree(stock)
            writer.worktree_movement(PoolChange(
                action="quarantined", repo=key, path=stock,
                at=at))
            continue
        if not ops.move_tree(stock, path):
            raise DispatchRefusal(
                f"git would not move the pool's prepared "
                f"tree at {stock} to the course's path "
                f"{path}: the take stands unmade and "
                f"the tree stands in the pool")
        ok, err = ops.checkout_branch(path, branch)
        if not ok:
            _restore(ops, path, stock, branch)
            raise DispatchRefusal(
                f"the course's branch could not stand "
                f"in the taken tree at {path}: {err} — "
                f"the tree stands restored to the pool")
        if ops.current_branch(path) != branch \
                or not ops.clean(path):
            _restore(ops, path, stock, branch)
            raise DispatchRefusal(
                f"the taken tree at {path} could not be "
                f"verified on {branch} standing clean: "
                f"it stands restored to the pool, and "
                f"no dispatch stands for it")
        writes = writer.worktree_bound(
            row["id"], name=course, path=path,
            worker=worker, at=at)
        if not writes:
            _restore(ops, path, stock, branch)
            raise DispatchRefusal(
                f"the pool row for {stock} no longer "
                f"stands prepped — another take drew "
                f"it in the act: the tree stands "
                f"restored to the pool, and this "
                f"dispatch takes nothing")
        return {"repo": key, "course": course,
                "branch": branch, "path": path,
                "created": True, "took": True}
    return None


def _restore(ops: WorktreeOps, path: str, stock: str,
             branch: str) -> None:
    """A refused take's tree goes back to the pool:
    moved to its stock path, reset to origin/main by
    the pool's own sync, its course branch deleted.
    Best effort by shape — the refusal that called it
    names what stands if a step cannot."""
    ops.move_tree(path, stock)
    if Path(stock).exists():
        ops.sync(stock)
    ops.delete_branch(branch)


def _prepped_rows(db, key: str) -> list[dict]:
    """The repo's standing prepped rows, oldest first.
    The read resolves the repo in the layer by its
    name (and its owner, where the key carries one):
    the fill writes its rows under the repo's full
    name while a dispatch may key the repo by its
    short name — the take reads the queue the fill
    actually wrote, under either keying."""
    owner, _, name = key.rpartition("/")
    rows = db.execute(
        "SELECT q.id, q.path, q.prepped_at"
        " FROM worktree_queue q"
        " JOIN repositories r ON r.id = q.repository_id"
        " WHERE r.name = %s AND (%s = '' OR r.owner = %s)"
        " AND q.state = 'prepped'"
        " ORDER BY q.prepped_at, q.id",
        (name, owner, owner),
    ).fetchall()
    return [{"id": int(r[0]), "path": str(r[1]),
             "prepped_at": r[2]} for r in rows]


def _queue_rows(db, path: str) -> list[dict]:
    """The queue rows standing for one tree's path —
    the bridge keys its rows by path, and so does this
    read."""
    rows = db.execute(
        "SELECT state FROM worktree_queue WHERE path = %s"
        " AND state IN ('prepped', 'taken')",
        (path,),
    ).fetchall()
    return [{"path": path, "state": str(r[0])} for r in rows]
