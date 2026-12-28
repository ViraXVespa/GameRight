from __future__ import annotations
import time
from pathlib import Path
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_dsn


def _pool_connect(ctx):
    """Open the worktree pool's acting connection, in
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
            lines=["the worktree pool stands on the domain "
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


def worktrees_cmd(ctx) -> tuple[str, dict]:
    """The worktree assignment pool (issues #1731,
    #1958): one act of the pool's fill — prepare,
    release, cycle — or its standing state read off the
    domain layer's worktree_queue. The acts run the git
    substrate and write what stands through the write
    side's bridge; the assignment itself is the draw's
    act (domainassign), not this command's. The list
    reads rows and touches nothing."""
    from dataclasses import replace as _replace

    from ..domainpool import DomainPool
    from ..worktreepool import PoolRefusal, load_config

    args = ctx.args
    action = getattr(args, "action", None) or "list"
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
        if repo and (getattr(args, "size", None)
                     or getattr(args, "seats", None)):
            pool_repo = config.repo(repo)
            config.repos[repo] = _replace(
                pool_repo,
                size=int(getattr(args, "size", None)
                         or pool_repo.size),
                seats=int(getattr(args, "seats", None)
                          or pool_repo.seats),
            )
        pool = DomainPool(config, db)
        now = time.time()
        if action == "list":
            repos = [repo] if repo else sorted(config.repos)
            lines = []
            total_free = 0
            total_held = 0
            for name in repos:
                for row in pool.state(name):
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
                lines = ["the pool's queue stands empty"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={
                    "trees": total_free + total_held,
                    "free": total_free,
                    "held": total_held,
                }))
        if not repo:
            return _emit(ctx, Found(
                lines=[f"the {action} act names its repo "
                       f"(--repo, the domain's full name)"],
                status="FAIL", fields={"ok": False}))
        if action == "prepare":
            acts = pool.prepare(repo, now)
            lines = [
                f"{a['action']}: {a['path']}" for a in acts
            ] or [f"{repo}'s slots already stand at "
                  f"their configured arrangement"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"acts": acts}))
        if action == "release":
            result = pool.release(
                repo, now,
                worker=getattr(args, "worker", None) or "",
                path=getattr(args, "path", None) or "",
            )
            return _emit(ctx, Found(
                lines=[
                    f"released {result['path']} — reset, "
                    f"verified, standing prepared",
                ],
                status="PASS", fields=result))
        if action == "cycle":
            result = pool.cycle(repo, now)
            lines = [
                f"reaped {len(result['reaped'])} finished "
                f"take(s); prepared "
                f"{len(result['prepared'])} tree(s); "
                f"{len(result['standing'])} standing",
            ]
            lines += [
                f"refused: {r['path']} — {r['refusal']}"
                for r in result["refused"]
            ]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={
                    "reaped": len(result["reaped"]),
                    "prepared": len(result["prepared"]),
                    "refused": len(result["refused"]),
                    "standing": len(result["standing"]),
                }))
        return _emit(ctx, Found(
            lines=[
                f"no pool act is named {action!r}: the acts "
                f"are prepare, release, cycle, list — the "
                f"assignment itself is the draw's act "
                f"(domainassign), not the pool's",
            ],
            status="FAIL", fields={"ok": False}))
    except PoolRefusal as refusal:
        return _emit(ctx, Found(
            lines=[str(refusal)], status="FAIL",
            fields={"ok": False}))
    finally:
        db.close()
