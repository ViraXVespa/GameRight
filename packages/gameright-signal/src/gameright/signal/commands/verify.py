from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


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


def _repo_id(db, repo):
    parts = repo.split("/", 1)
    if len(parts) != 2 or not all(parts):
        return None
    row = db.execute(
        "SELECT id FROM repositories"
        " WHERE owner = %s AND name = %s",
        (parts[0], parts[1])).fetchone()
    return int(row[0]) if row is not None else None


_ACTS = ("record", "standing", "pools", "mistake",
         "regression", "sweep", "sweeps", "assign",
         "assignments")
_POOL_ACTS = ("pools", "mistake", "regression",
              "sweep", "sweeps")
_ASSIGN_ACTS = ("assign", "assignments")


def verify_cmd(ctx) -> tuple[str, dict]:
    """The verification state (issue #1579): a
    landing moves its issue into verification, and
    closure is an outcome recorded by a deliberate
    act — `record` (passed or failed on the issue's
    newest unoutcomed entry; a partial entry's pass
    leaves the issue standing on its remainder) and
    `standing` (the standings as they stand) stand
    here; the pools and everything derived over
    them — `pools`, `mistake`, and slice 3's
    `regression`, `sweep`, `sweeps` — stand in
    the pools module, and slice 4's `assign` and
    `assignments` in verify_assign.py (the split
    is the file cap's, the surface is one). The
    DSN comes from --dsn, from a deployment that
    declares the domain layer, or from the DSN
    environment variable; it is never printed"""
    action = str(
        getattr(ctx.args, "action", "") or "standing").strip()
    if action not in _ACTS:
        return _refuse(
            ctx, f"the verification acts are "
                 f"{' | '.join(_ACTS)}, and "
                 f"{action!r} is none of them")
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    number = getattr(ctx.args, "issue", None)
    outcome = str(
        getattr(ctx.args, "outcome", "") or "").strip()
    by = str(getattr(ctx.args, "by", "") or "").strip()
    note = str(getattr(ctx.args, "note", "") or "").strip()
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
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        if action in _ASSIGN_ACTS:
            from .verify_assign import assign_cmd
            return assign_cmd(ctx, action, db, repo)
        if action in _POOL_ACTS:
            from .verify_pools import pools_cmd
            return pools_cmd(ctx, action, db, repo)
        from ..domainwrite import verifications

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
