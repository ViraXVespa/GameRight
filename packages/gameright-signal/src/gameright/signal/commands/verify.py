from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def _pool_refusal(ctx, pool, pools):
    return _refuse(
        ctx, f"a pool is one of {' | '.join(pools)}, "
             f"and {pool!r} is none of them")


def _refuse(ctx, line):
    return _emit(ctx, Found(
        lines=[line], status="FAIL",
        fields={"ok": False}))


def _fields(names, row):
    return dict(zip(names, row))


_ENTRY = ("id", "issue_id", "pull_request_id",
          "merge_sha", "partial", "remainder",
          "entered_at", "outcome", "outcome_at",
          "outcome_by", "outcome_note")
_STANDING = ("issue_id", "repository_id", "number",
             "entry_id", "pull_request_id", "partial",
             "remainder", "entered_at", "outcome",
             "outcome_at", "outcome_by", "standing")
_POOL = ("issue_id", "repository_id", "number",
         "entry_id", "pool", "entered_at")
_MISTAKE = ("id", "issue_id", "kind", "pool",
            "recorded_by", "recorded_at", "note")


def _entry_fields(row):
    return _fields(_ENTRY, row)


def _standing_fields(row):
    return _fields(_STANDING, row)


def _standing_line(row):
    fields = _standing_fields(row)
    line = (f"#{fields['number']}"
            f" [{fields['standing']}]")
    if fields["partial"]:
        line += f" — partial: {fields['remainder']}"
    if fields["outcome"]:
        line += (f" — outcome {fields['outcome']}"
                 f" by {fields['outcome_by']}")
    return line


def _pool_fields(row):
    return _fields(_POOL, row)


def _mistake_fields(row):
    return _fields(_MISTAKE, row)


def _repo_id(db, repo):
    parts = repo.split("/", 1)
    if len(parts) != 2 or not all(parts):
        return None
    row = db.execute(
        "SELECT id FROM repositories"
        " WHERE owner = %s AND name = %s",
        (parts[0], parts[1])).fetchone()
    return int(row[0]) if row is not None else None


def verify_cmd(ctx) -> tuple[str, dict]:
    """The verification state (issue #1579): a
    landing moves its issue into verification, and
    closure is an outcome recorded by a deliberate
    act — `record` (passed or failed on the issue's
    newest unoutcomed entry; a partial entry's pass
    leaves the issue standing on its remainder),
    `standing` (the standings as they stand),
    `pools` (each in-verification issue's pool,
    derived from the labels it carries, with the
    triage-mistake record's standing stated as the
    pools' calibration), and `mistake` (record one
    triage mistake against an issue, by a named
    recorder). The DSN comes from --dsn, from a
    deployment that declares the domain layer, or
    from the DSN environment variable; it is never
    printed"""
    action = str(
        getattr(ctx.args, "action", "") or "standing").strip()
    if action not in ("record", "standing", "pools",
                      "mistake"):
        return _refuse(
            ctx, f"the verification acts are record | "
                 f"standing | pools | mistake, and "
                 f"{action!r} is none of them")
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    number = getattr(ctx.args, "issue", None)
    outcome = str(
        getattr(ctx.args, "outcome", "") or "").strip()
    by = str(getattr(ctx.args, "by", "") or "").strip()
    note = str(getattr(ctx.args, "note", "") or "").strip()
    kind = str(getattr(ctx.args, "kind", "") or "").strip()
    pool = str(getattr(ctx.args, "pool", "") or "").strip()
    if action == "record":
        if not repo or number is None:
            return _refuse(
                ctx, "a record names its issue: --repo "
                     "and --issue carry its card")
        if outcome not in ("passed", "failed"):
            return _refuse(
                ctx, "an outcome is passed or failed: "
                     "--outcome carries the verdict "
                     "the verification came to")
        if not by:
            return _refuse(
                ctx, "an outcome names its recorder: "
                     "--by carries who or what verified; "
                     "an unowned outcome is a stamp, "
                     "not a verification")
    if action == "mistake":
        from ..domainwrite.verification_pools import (
            MISTAKE_KINDS, POOLS)
        if not repo or number is None:
            return _refuse(
                ctx, "a mistake record names its "
                     "issue: --repo and --issue carry "
                     "its card")
        if kind not in MISTAKE_KINDS:
            return _refuse(
                ctx, f"a triage mistake is one of "
                     f"{' | '.join(MISTAKE_KINDS)}: "
                     f"--kind carries which, and "
                     f"{kind!r} is none of them")
        if pool and pool not in POOLS:
            return _pool_refusal(ctx, pool, POOLS)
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
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite import (
            verification_pools, verifications)

        repo_id = None
        if repo:
            repo_id = _repo_id(db, repo)
            if repo_id is None:
                return _refuse(
                    ctx, f"no repository row stands "
                         f"for {repo}")
        if action == "standing":
            rows = verifications.standings(
                db, repo_id,
                int(number) if number is not None else None)
            lines = [_standing_line(r) for r in rows] \
                or ["no verification entry stands"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True,
                        "rows": [_standing_fields(r)
                                 for r in rows]}))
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
                lines.append(
                    f"pool {name}: {len(members)} standing")
                for r in members:
                    lines.append(
                        f"  #{r[2]} — entered {r[5]}")
                wrong = per_pool.get(name, 0)
                if wrong:
                    lines.append(
                        f"  calibration: {wrong} wrong-pool"
                        f" record(s) name this pool")
            if by_kind:
                lines.append(
                    "triage-mistake record: "
                    + ", ".join(
                        f"{k} {by_kind[k]}"
                        for k in verification_pools.MISTAKE_KINDS
                        if k in by_kind))
            else:
                lines.append(
                    "triage-mistake record: none stands")
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True,
                        "rows": [_pool_fields(r)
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
            fields = _mistake_fields(row)
            lines = [f"the triage mistake stands "
                     f"recorded for {repo}#{number}: "
                     f"{kind} by {by}"]
            if fields["pool"]:
                lines.append(
                    f"the pool it names: "
                    f"{fields['pool']}")
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True, "row": fields}))
        row = verifications.record_outcome(
            db, repo_id, int(number), outcome,
            by=by, note=note or None)
        if row is None:
            db.rollback()
            return _refuse(
                ctx, f"no unoutcomed verification "
                     f"entry stands for {repo}"
                     f"#{number}")
        db.commit()
        fields = _entry_fields(row)
        lines = [f"the outcome stands recorded for "
                 f"{repo}#{number}: {outcome}"
                 f" by {by}"]
        if fields["partial"]:
            lines.append(
                f"the entry stands partial — its "
                f"remainder stands: "
                f"{fields['remainder']}")
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={"ok": True, "row": fields}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the verification act failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
