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
and the next row is tried) is bound to the course in
its slot (GR #2361's slot form: the pool's standing
dirs are the surface's seat slots, each holding its
tree, its install, and its scratch): the course's
branch (``seat/<course>``) stands created at the
tree's head and checked out in the slot's tree, the
result verified (on its branch, clean), and the
binding written through the write side
(``domainwrite.worktree_bound``): in one transaction
the row is re-keyed to the course — its name the
course, its path the slot tree's path — stands
``taken`` with the take stamped, and links the
holding worker's open Job where one stands. The
take's return names the slot dir, so the seat's
install and scratch live in the slot from the act.
At a first dispatch the Job does not yet — the
emission's own ingestion opens it — and the row
records the take without the link.

Where no prepared tree stands, the dispatch-born
creation is the fallback, named as the fallback:
the course's branch and tree created from
``origin/main`` in one git act at the course's own
path (``worktrees/<repo>/<course>``), the take
written through the bridge (a prepared movement,
then an assigned one) so the queue row stands
``taken`` under the course's name, and the pool's
cycle refills the stock behind it. The fallback is
not the design; a pool standing empty at a dispatch
is the fill's lag, priced on the queue's own
record. A fallback tree stands in no slot — its
seat's storage has no slot to live in — and that
absence is the fallback's stated limit; the pool's
release adopts the tree into a free slot when it
returns.

Refusals are plain and final for the act: a failed
fetch (no take against refs the act could not
refresh), the course's branch already standing, a
tree already standing at the course's own path in
git's registry off its own act, an unverifiable
result (the tree reset to the pool in the act where
the act can, the refusal naming what stands). A
course whose row stands taken, its tree on its own
branch standing clean, is the dispatch's own
earlier act read back: the leg names it as standing
and returns it; a taken row whose tree does not so
stand refuses, the row standing on the queue's
record for the desk to read.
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

    taken = _taken_row(db, course)
    if taken is not None:
        held = taken["path"]
        if Path(held).exists() \
                and ops.current_branch(held) == branch \
                and ops.clean(held):
            return {"repo": key, "course": course,
                    "branch": branch, "path": held,
                    "created": False, "took": False,
                    "slot": _slot_of(pool, held)}
        raise DispatchRefusal(
            f"the course {course} already stands taken "
            f"at {held}, and the tree there does not "
            f"stand on {branch} standing clean: the take "
            f"stands on the queue's record for the desk "
            f"to read, and no second dispatch stands "
            f"for the course")
    if not ops.fetch():
        raise DispatchRefusal(
            f"the fetch of {key}'s origin failed: no "
            f"tree is born against refs the act could "
            f"not refresh")
    base = ops.main_head()
    if path in ops.list_trees() or Path(path).exists():
        raise DispatchRefusal(
            f"a tree already stands at the course's own "
            f"path {path} off this act: the standing "
            f"tree is the desk's to read before the "
            f"course is dispatched again")
    if ops.branch_stands(branch):
        raise DispatchRefusal(
            f"the branch {branch} already stands in "
            f"{key}: name the course's own branch, or "
            f"land and delete the standing one first")
    bound = _take_prepped(
        db, writer, ops, key, course, branch, worker, at)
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
            "created": True, "took": False, "slot": ""}


def _slot_of(pool, path: str) -> str:
    """The slot dir a tree path stands in, or "" where
    the tree stands in no slot (a fallback tree, or
    stock not yet adopted)."""
    n = pool.slot_number(path)
    return pool.slot_dir(n) if n is not None else ""


def _take_prepped(db, writer: DomainWriter,
                  ops: WorktreeOps, key: str, course: str,
                  branch: str, worker: str,
                  at: float) -> dict | None:
    """The take: the repo's oldest prepared tree that
    verifies is bound to the course in its slot — the
    course's branch checked out in the tree where it
    stands, its row bound to the course at the tree's
    own path in the binding's transaction, the slot
    named in the return. Returns the standing account,
    or None where no prepared tree stands to take
    (the caller's fallback). A candidate whose reset
    cannot be verified is quarantined in the act and
    the next is tried; an act that fails after the
    branch stands resets the tree to the pool before
    it refuses."""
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
        ok, err = ops.checkout_branch(stock, branch)
        if not ok:
            raise DispatchRefusal(
                f"the course's branch could not stand "
                f"in the prepared tree at {stock}: "
                f"{err} — the tree stands in the pool, "
                f"and no dispatch stands for the course")
        if ops.current_branch(stock) != branch \
                or not ops.clean(stock):
            ops.sync(stock)
            ops.delete_branch(branch)
            raise DispatchRefusal(
                f"the taken tree at {stock} could not "
                f"be verified on {branch} standing "
                f"clean: it stands reset in the pool, "
                f"and no dispatch stands for it")
        writes = writer.worktree_bound(
            row["id"], name=course, path=stock,
            worker=worker, at=at)
        if not writes:
            ops.sync(stock)
            ops.delete_branch(branch)
            raise DispatchRefusal(
                f"the pool row for {stock} no longer "
                f"stands prepped — another take drew "
                f"it in the act: the tree stands reset "
                f"in the pool, and this dispatch takes "
                f"nothing")
        return {"repo": key, "course": course,
                "branch": branch, "path": stock,
                "created": True, "took": True,
                "slot": _slot_of(ops.pool, stock)}
    return None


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


def _taken_row(db, course: str) -> dict | None:
    """The taken row standing under a course's name,
    or None: the binding re-keys its row to the
    course, and the read-back leg finds the course's
    take by that name, wherever its tree stands."""
    rows = db.execute(
        "SELECT path FROM worktree_queue"
        " WHERE name = %s AND state = 'taken'"
        " ORDER BY taken_at DESC LIMIT 1",
        (course,),
    ).fetchall()
    return {"path": str(rows[0][0])} if rows else None
