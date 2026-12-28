from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .verify import _fields, _repo_id, _refuse


_POOL = ("issue_id", "repository_id", "number",
         "entry_id", "pool", "entered_at")
_MISTAKE = ("id", "issue_id", "kind", "pool",
            "recorded_by", "recorded_at", "note")
_REGRESSION = ("id", "repository_id", "door", "verdict",
               "recorded_by", "recorded_at", "note")
_SWEEP = ("id", "pool", "swept_at", "interval_seconds",
          "members", "passed", "failed", "standing",
          "unread", "doors")


def _pool_refusal(ctx, pool, pools):
    names = " | ".join(pools)
    return _refuse(ctx, f"a pool is one of {names}, "
                        f"and {pool!r} is none of them")


def _sweep_line(row):
    f = _fields(_SWEEP, row)
    return (
        f"pool {f['pool']}: {f['members']} read,"
        f" {f['passed']} passed, {f['failed']} failed,"
        f" {f['standing']} left standing,"
        f" {f['unread']} door-unread"
        f" (interval {f['interval_seconds']}s)")


def pools_cmd(ctx, action, db, repo) -> tuple[str, dict]:
    """The verification pools and everything derived
    over them (issue #1579, slices 2–3): `pools`,
    `mistake`, `regression`, `sweep`, `sweeps`. The
    other acts (record | standing) stand in
    verify.py; the split is the file cap's, the
    surface is one."""
    from ..domainwrite import (
        verification_crank, verification_pools,
        verification_sweeps)

    number = getattr(ctx.args, "issue", None)
    by = str(getattr(ctx.args, "by", "") or "").strip()
    note = str(getattr(ctx.args, "note", "") or "").strip()
    kind = str(getattr(ctx.args, "kind", "") or "").strip()
    pool = str(getattr(ctx.args, "pool", "") or "").strip()
    door = str(getattr(ctx.args, "door", "") or "").strip()
    verdict = str(getattr(ctx.args, "verdict", "") or "").strip()
    if action == "mistake":
        if not repo or number is None:
            return _refuse(
                ctx, "a mistake record names its "
                     "issue: --repo and --issue carry "
                     "its card")
        if kind not in verification_pools.MISTAKE_KINDS:
            return _refuse(
                ctx, f"a triage mistake is one of "
                     f"{' | '.join(verification_pools.MISTAKE_KINDS)}: "
                     f"--kind carries which, and "
                     f"{kind!r} is none of them")
        if pool and pool not in verification_pools.POOLS:
            return _pool_refusal(
                ctx, pool, verification_pools.POOLS)
        if kind == "wrong-pool" and not pool:
            return _refuse(
                ctx, "a wrong-pool record names its "
                     "pool: --pool carries the pool "
                     "it calls wrong")
        if not by:
            return _refuse(
                ctx, "a triage record names its "
                     "recorder: --by carries who "
                     "recorded it")
    if action == "regression":
        if not repo:
            return _refuse(
                ctx, "a regression record names its "
                     "repository: --repo carries it")
        if not door:
            return _refuse(
                ctx, "a regression record names its "
                     "door: --door carries it")
        if verdict not in verification_sweeps.VERDICTS:
            return _refuse(
                ctx, f"a regression verdict is one of "
                     f"{' | '.join(verification_sweeps.VERDICTS)}: "
                     f"--verdict carries which, and "
                     f"{verdict!r} is neither")
        if not by:
            return _refuse(
                ctx, "a regression record names its "
                     "recorder: --by carries who or "
                     "what ran it")
    if action == "sweep" and pool \
            and pool not in verification_pools.POOLS:
        return _pool_refusal(
            ctx, pool, verification_pools.POOLS)
    repo_id = None
    if repo:
        repo_id = _repo_id(db, repo)
        if repo_id is None:
            return _refuse(
                ctx, f"no repository row stands "
                     f"for {repo}")
    try:
        if action == "pools":
            if pool and pool not in verification_pools.POOLS:
                return _pool_refusal(
                    ctx, pool, verification_pools.POOLS)
            rows = verification_pools.pools(
                db, repo_id, pool or None)
            per_pool, by_kind = \
                verification_pools.mistake_standing(db, repo_id)
            lines = []
            for name in verification_pools.POOLS:
                if pool and name != pool:
                    continue
                members = [r for r in rows if r[4] == name]
                lines.append(f"pool {name}: {len(members)} standing")
                for r in members:
                    lines.append(f"  #{r[2]} — entered {r[5]}")
                wrong = per_pool.get(name, 0)
                if wrong:
                    lines.append(
                        f"  calibration: {wrong} wrong-pool"
                        f" record(s) name this pool")
            if by_kind:
                lines.append(
                    "triage-mistake record: " + ", ".join(
                        f"{k} {by_kind[k]}"
                        for k in verification_pools.MISTAKE_KINDS
                        if k in by_kind))
            else:
                lines.append("triage-mistake record: none stands")
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True,
                        "rows": [_fields(_POOL, r)
                                 for r in rows],
                        "calibration": {
                            "wrong_pool_by_pool": per_pool,
                            "by_kind": by_kind}}))
        if action == "mistake":
            row = verification_pools.record_triage_mistake(
                db, repo_id, int(number), kind,
                pool=pool or None, by=by,
                note=note or None)
            if row is None:
                db.rollback()
                return _refuse(
                    ctx, f"no issue row stands for "
                         f"{repo}#{number}")
            db.commit()
            fields = _fields(_MISTAKE, row)
            lines = [f"the triage mistake stands "
                     f"recorded for {repo}#{number}: "
                     f"{kind} by {by}"]
            if fields["pool"]:
                lines.append(f"the pool it names: {fields['pool']}")
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True, "row": fields}))
        if action == "regression":
            row = verification_sweeps.record_regression(
                db, repo_id, door, verdict,
                by=by, note=note or None)
            if row is None:
                db.rollback()
                return _refuse(
                    ctx, f"no repository row stands "
                         f"for {repo}")
            db.commit()
            fields = _fields(_REGRESSION, row)
            return _emit(ctx, Found(
                lines=[f"the regression record stands "
                       f"for {repo} door {door}: "
                       f"{verdict} by {by}"],
                status="PASS",
                fields={"ok": True, "row": fields}))
        if action == "sweep":
            if pool:
                try:
                    rows = [verification_crank.crank_pool(db, pool)]
                except ValueError as exc:
                    db.rollback()
                    return _refuse(ctx, str(exc))
            else:
                rows = verification_crank.crank_due(db)
            db.commit()
            lines = [_sweep_line(r) for r in rows] \
                or ["no pool stands due"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True,
                        "rows": [_fields(_SWEEP, r)
                                 for r in rows]}))
        rows = verification_sweeps.sweeps(db)
        declared = \
            verification_sweeps.sweep_configuration(db)
        standing = \
            verification_sweeps.regression_standing(
                db, repo_id)
        lines = []
        if declared:
            lines.append(
                "sweep configuration: "
                + ", ".join(
                    f"{name} every {declared[name]}s"
                    for name in verification_pools.POOLS
                    if name in declared))
        else:
            lines.append(
                "sweep configuration: no interval "
                "stands declared")
        lines += [_sweep_line(r) for r in rows] or [
            "no sweep stands recorded"]
        for r in standing:
            lines.append(
                f"regression record: repo {r[0]} door"
                f" {r[1]} — {r[2]} record(s), newest"
                f" {r[3]}")
        if not standing:
            lines.append("regression record: none stands")
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={"ok": True,
                    "rows": [_fields(_SWEEP, r)
                             for r in rows],
                    "configuration": declared,
                    "regression": [
                        {"repository_id": r[0], "door": r[1],
                         "records": r[2],
                         "newest_verdict": r[3],
                         "newest_at": r[4]}
                        for r in standing]}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the verification act failed: {exc}"],
            status="FAIL", fields={"ok": False}))
