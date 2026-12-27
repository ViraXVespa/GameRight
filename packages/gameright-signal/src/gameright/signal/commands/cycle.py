from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def stamp_cycle_cmd(ctx) -> tuple[str, dict]:
    """The deployment cycle's completion stamp
    (issue #2255): the cycle's own write of its
    standing record — the moment it completed, its
    result word, the head it carried — read back as
    the act's evidence. The deployment update fires
    this step at every cycle's completion, current
    and failed alike, so the layer carries the
    cycle's last completion as a row the conditions
    hold against the cycle's bound; a cycle that
    stops completing derives its condition from the
    row's aging, not from a human's next read of its
    log. Run by hand it is the rehearsal form. The
    DSN comes from --dsn, from a deployment that
    declares the domain layer, or from the DSN
    environment variable; it is never printed."""
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite.cycle import stamp_deployment_cycle

        result = str(getattr(ctx.args, "result", "") or "")
        if not result:
            return _emit(ctx, Found(
                lines=["the stamp names its cycle's result: "
                       "--result carries the cycle's own word "
                       "(current, updated, failed) and the stamp "
                       "refuses without it"],
                status="FAIL", fields={"ok": False}))
        head = str(getattr(ctx.args, "head", "") or "") or None
        row = stamp_deployment_cycle(db, result, head)
        db.commit()
        return _emit(ctx, Found(
            lines=[f"the cycle's completion stands stamped: "
                   f"{row[1]}, completed {row[0]}"
                   + (f", head {row[2]}" if row[2] else "")
                   + " — the standing record carries the "
                     "cycle's own act"],
            status="PASS",
            fields={"ok": True, "result": row[1],
                    "completed_at": str(row[0]),
                    "head": row[2]}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the cycle stamp failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
