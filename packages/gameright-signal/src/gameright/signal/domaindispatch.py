"""Worktrees born at dispatch (GR #2246, stoppage
step 4): the desk's dispatch emission creates the
course's branch and tree in the act, and the queue
row records the take in the same act.

The form this replaces stands on GR #2137's charged
reads: the generic pool prepped tenancy (``pool-<n>``
trees, clean at main, named for no course) and nobody
took it — zero takes in the eight hours after it
stood, across three desks dispatching continuously —
because the house's work binds to course-named trees
on course branches, and no act existed by which a
prepped tree became a course's tree. So seats ran the
raw ``git worktree add`` the pool existed to pre-empt.

Here the prep act moves to the dispatch, keyed by
course: on a ``started`` emission naming a course,
the branch ``seat/<course>`` and the tree
``worktrees/<repo>/<course>`` stand created from
``origin/main`` in one git act, verified, and the
take is written through the write side's bridge
(``domainwrite.worktree_movement``: a prepared
movement, then an assigned one) so the queue row
stands ``taken`` with the course as its name. The
bridge links the row's Job where the worker's open
Job already stands; at a first dispatch it does not
yet — the emission's own ingestion opens it — and
the row records the take without the link.

Refusals are plain and final for the act: a failed
fetch (no tree is born against refs the act could
not refresh), the course's branch already standing,
the course's path already standing in git's registry
off its own act, an unverifiable result. A tree that
stands already on its own branch, clean, with its
row taken, is the dispatch's own earlier act read
back: the leg names it as standing and returns it.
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
    """The dispatch act: the course's branch and tree
    stand created, and the queue row records the take.
    Returns what stands: the branch, the path, the
    base, and whether the act created them or read
    its own earlier act back."""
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
                "created": False}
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
            "branch": branch, "path": path, "created": True}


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
