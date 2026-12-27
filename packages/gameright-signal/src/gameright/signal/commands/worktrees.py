from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_dsn


def _pool_connect(ctx):
    """Open the worktree queue's acting connection, in
    populate's DSN form (a deployment declaring the
    domain layer first, then --dsn, then the domain
    DSN's environment variable; the value is never
    printed), or the plain-words refusal the command
    answers with: (connection, None) or (None, Found)."""
    from ..domaininit import names_domain_database
    from ..setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the worktree queue stands on the domain "
                   "layer's PostgreSQL: name its DSN (--dsn, a "
                   "deployment declaring the domain layer, or the "
                   f"{DSN_ENV} environment variable)"],
            status="FAIL", fields={"ok": False})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False})
    return psycopg.connect(dsn), None


_RETIRED = ("prepare", "release", "cycle")


def worktrees_cmd(ctx) -> tuple[str, dict]:
    """The worktree queue's standing read (issues
    #1731, #1958; the fill retired at #2246): the
    queue's standing rows read off the domain layer,
    never git's registry. The pool's fill — prepare,
    release, cycle — retired with the generic pool:
    no prepared tenancy stands, a course's branch and
    tree are born at its dispatch (``signal emit
    --course``), and the retired acts refuse by name.
    The list reads rows and touches nothing."""
    from ..domainpool import read_queue
    from ..worktreepool import load_config

    args = ctx.args
    action = getattr(args, "action", None) or "list"
    if action in _RETIRED:
        return _emit(ctx, Found(
            lines=[
                f"the {action} act retired at issue #2246 "
                f"with the generic pool: no prepared "
                f"tenancy stands to fill, return, or "
                f"cycle — a course's branch and tree are "
                f"born at its dispatch (signal emit "
                f"--course), and the queue records the "
                f"take",
            ],
            status="FAIL", fields={"ok": False}))
    if action != "list":
        return _emit(ctx, Found(
            lines=[
                f"no worktree act is named {action!r}: "
                f"the list is the command's whole surface "
                f"now (the fill's acts retired at issue "
                f"#2246)",
            ],
            status="FAIL", fields={"ok": False}))
    db, refusal = _pool_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        workspace = getattr(args, "workspace", None) \
            or str(Path.home() / "workspace")
        config = load_config(getattr(args, "config", None),
                             workspace)
        repo = getattr(args, "repo", None) or ""
        repos = [repo] if repo else sorted(config.repos)
        lines = []
        total_free = 0
        total_held = 0
        for name in repos:
            for row in read_queue(db, name):
                if row["state"] == "taken":
                    total_held += 1
                    lines.append(
                        f"{row['repo']} {row['path']} — "
                        f"taken by {row['worker'] or 'a Job'}"
                        f" (job {row['job_id']})")
                else:
                    total_free += 1
                    lines.append(
                        f"{row['repo']} {row['path']} — "
                        f"prepped, standing free")
        if not lines:
            lines = ["the worktree queue stands empty"]
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={
                "trees": total_free + total_held,
                "free": total_free,
                "held": total_held,
            }))
    finally:
        db.close()
