from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def _entry_fields(row):
    return {
        "id": row[0], "issue_id": row[1],
        "pull_request_id": row[2], "merge_sha": row[3],
        "partial": row[4], "remainder": row[5],
        "entered_at": row[6], "outcome": row[7],
        "outcome_at": row[8], "outcome_by": row[9],
        "outcome_note": row[10],
    }


def _standing_fields(row):
    return {
        "issue_id": row[0], "repository_id": row[1],
        "number": row[2], "entry_id": row[3],
        "pull_request_id": row[4], "partial": row[5],
        "remainder": row[6], "entered_at": row[7],
        "outcome": row[8], "outcome_at": row[9],
        "outcome_by": row[10], "standing": row[11],
    }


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


def verify_cmd(ctx) -> tuple[str, dict]:
    """The verification state (issue #1579): a
    landing moves its issue into verification, and
    closure is a verification outcome recorded by a
    deliberate act — `record` (the outcome on an
    issue's newest unoutcomed entry: passed, the
    landed work verified — on a partial entry, its
    landed part, the issue standing on its
    remainder; failed, the issue returned to the
    work), and `standing` (the standings as they
    stand, each issue's derived from its newest
    entry). Until this state stood, a merge closed
    its issue as a consequence and nothing examined
    the closure. The DSN comes from --dsn, from a
    deployment that declares the domain layer, or
    from the DSN environment variable; it is never
    printed."""
    action = str(
        getattr(ctx.args, "action", "") or "standing").strip()
    if action not in ("record", "standing"):
        return _emit(ctx, Found(
            lines=[f"the verification acts are record | "
                   f"standing, and {action!r} is neither"],
            status="FAIL", fields={"ok": False}))
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    number = getattr(ctx.args, "issue", None)
    outcome = str(
        getattr(ctx.args, "outcome", "") or "").strip()
    by = str(getattr(ctx.args, "by", "") or "").strip()
    note = str(getattr(ctx.args, "note", "") or "").strip()
    if action == "record":
        if not repo or number is None:
            return _emit(ctx, Found(
                lines=["a record names its issue: --repo "
                       "and --issue carry the card the "
                       "outcome stands on"],
                status="FAIL", fields={"ok": False}))
        if outcome not in ("passed", "failed"):
            return _emit(ctx, Found(
                lines=["an outcome is passed or failed: "
                       "--outcome carries the verdict "
                       "the verification came to"],
                status="FAIL", fields={"ok": False}))
        if not by:
            return _emit(ctx, Found(
                lines=["an outcome names its recorder: "
                       "--by carries who or what "
                       "verified — a sweep, a desk, a "
                       "hand; an unowned outcome is a "
                       "stamp, not a verification"],
                status="FAIL", fields={"ok": False}))
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite import verifications

        repo_id = None
        if repo:
            repo_id = _repo_id(db, repo)
            if repo_id is None:
                return _emit(ctx, Found(
                    lines=[f"no repository row stands "
                           f"for {repo}"],
                    status="FAIL", fields={"ok": False}))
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
            return _emit(ctx, Found(
                lines=[f"no unoutcomed verification "
                       f"entry stands for {repo}"
                       f"#{number}: the issue never "
                       f"landed into verification, or "
                       f"its newest entry already "
                       f"carries its outcome"],
                status="FAIL", fields={"ok": False}))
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
