from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def livestream_cmd(ctx) -> tuple[str, dict]:
    """The Author's livestream activation route
    (GR #3212, design statement 118): the one write
    face of the livestream periods record. --on opens
    a period — its row appended, start stamped,
    the route's name carried — and --off closes the
    open one, stamping its end on the same row. A
    second opening while a period stands open refuses
    in plain words at the record's one-open index,
    and a close with none open refuses likewise. No
    other face writes the record: no page control
    stands in any form, and the serve's live read
    derives the mode from the record and sets
    nothing. The DSN is never printed."""
    on = bool(getattr(ctx.args, "on", False))
    off = bool(getattr(ctx.args, "off", False))
    if on == off:
        return _emit(ctx, Found(
            lines=["the activation names its act: --on opens"
                   " a livestream period, --off closes the"
                   " open one — exactly one of them, and the"
                   " route refuses without it"],
            status="FAIL", fields={"ok": False}))
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite import DomainWriter
        from ..domainwrite.livestream import (
            ACTIVATION_ROUTE, LivestreamRefused)

        writer = DomainWriter(db)
        try:
            if on:
                period_id, started_at = writer.livestream_open(
                    ACTIVATION_ROUTE)
                return _emit(ctx, Found(
                    lines=[f"the livestream period stands open:"
                           f" period {period_id}, started"
                           f" {started_at.isoformat()}, set by"
                           f" {ACTIVATION_ROUTE} — the live read"
                           f" carries the direction at or after"
                           f" its start while it stands open"],
                    status="PASS",
                    fields={"ok": True, "period_id": period_id,
                            "started_at": started_at.isoformat(),
                            "route": ACTIVATION_ROUTE}))
            period_id, started_at, ended_at = (
                writer.livestream_close(ACTIVATION_ROUTE))
            return _emit(ctx, Found(
                lines=[f"the livestream period stands closed:"
                       f" period {period_id}, opened"
                       f" {started_at.isoformat()}, closed"
                       f" {ended_at.isoformat()} — the row"
                       f" stands as the record, and the live"
                       f" read carries no mode"],
                status="PASS",
                fields={"ok": True, "period_id": period_id,
                        "started_at": started_at.isoformat(),
                        "ended_at": ended_at.isoformat(),
                        "route": ACTIVATION_ROUTE}))
        except LivestreamRefused as refused:
            return _emit(ctx, Found(
                lines=[str(refused)],
                status="FAIL", fields={"ok": False}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the activation was not recorded: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
