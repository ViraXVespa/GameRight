from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def blocked_cmd(ctx) -> tuple[str, dict]:
    """The waiting desk's record (issue #2316): the
    desk names the card it is blocked on, the card
    blocking it, and itself. The blocker's close
    writes a delivery to that desk. The DSN is never
    printed."""
    issue = str(getattr(ctx.args, "issue", "") or "").strip()
    blocker = str(getattr(ctx.args, "by", "") or "").strip()
    desk = str(getattr(ctx.args, "desk", "") or "").strip()
    if not issue or not blocker or not desk:
        return _emit(ctx, Found(
            lines=["the wait names its card, its blocker, "
                   "and its desk: --issue OWNER/REPO#N, "
                   "--by OWNER/REPO#M, and --desk the "
                   "desk the close should wake, and the "
                   "write refuses without each of them"],
            status="FAIL", fields={"ok": False}))
    from ..domainwrite.blocked import parse_issue_ref

    if parse_issue_ref(issue) is None or parse_issue_ref(blocker) is None:
        return _emit(ctx, Found(
            lines=["--issue and --by each carry OWNER/REPO#N, "
                   "and this text does not — the write "
                   "refuses it whole"],
            status="FAIL", fields={"ok": False}))
    if parse_issue_ref(issue) == parse_issue_ref(blocker):
        return _emit(ctx, Found(
            lines=["a card does not block itself — the "
                   "write refuses it"],
            status="FAIL", fields={"ok": False}))
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite.blocked import (
            CardMissing, record_blocked_wait)

        try:
            wake_id = record_blocked_wait(db, issue, blocker, desk)
        except CardMissing as exc:
            db.rollback()
            return _emit(ctx, Found(
                lines=[str(exc)],
                status="FAIL", fields={"ok": False}))
        db.commit()
        return _emit(ctx, Found(
            lines=[f"the wait stands recorded: {desk} waits "
                   f"on {issue}, blocked by {blocker} — "
                   f"wake {wake_id}. The blocker's close "
                   f"writes {desk} a delivery."],
            status="PASS",
            fields={"ok": True, "wake_id": wake_id,
                    "desk": desk, "issue": issue,
                    "blocker": blocker}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the wait was not recorded: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
