from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def deliver_cmd(ctx) -> tuple[str, dict]:
    """The addressed delivery's standing write
    (issue #2269): a desk addresses one delivery
    row to any desk identity — the egress
    listener's pending set is the table read by
    desk, and this is the write that stands a row
    in it by machinery, where before it the only
    route was a hand-written row. The row's shape
    is the consumers' own; the read layer's
    presentation trigger wakes the addressed
    desk's listener on the insert. The DSN comes
    from --dsn, from a deployment that declares
    the domain layer, or from the DSN environment
    variable; it is never printed."""
    desk = str(getattr(ctx.args, "desk", "") or "").strip()
    summary = str(getattr(ctx.args, "summary", "") or "").strip()
    kind = str(getattr(ctx.args, "kind", "") or "").strip() \
        or "desk.notice"
    if not desk or not summary:
        return _emit(ctx, Found(
            lines=["the delivery names its desk and its "
                   "summary: --desk carries the desk "
                   "identity it addresses and --summary "
                   "the notice itself, and the write "
                   "refuses without either"],
            status="FAIL", fields={"ok": False}))
    import json

    refs_text = str(getattr(ctx.args, "refs", "") or "").strip()
    if refs_text:
        try:
            refs = json.loads(refs_text)
        except ValueError:
            return _emit(ctx, Found(
                lines=["--refs carries JSON (the refs "
                       "form the deliveries rows stand "
                       "in) and this text does not "
                       "parse as JSON — the write "
                       "refuses it whole"],
                status="FAIL", fields={"ok": False}))
    else:
        refs = {}
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite.deliveries import write_delivery

        row = write_delivery(db, desk, kind, summary, refs)
        db.commit()
        return _emit(ctx, Found(
            lines=[f"the delivery stands addressed: "
                   f"row {row[0]} to desk {row[1]}, "
                   f"kind {row[2]} — standing in its "
                   f"pending set until its listener's "
                   f"ack marks it delivered"],
            status="PASS",
            fields={"ok": True, "delivery_id": row[0],
                    "desk": row[1], "kind": row[2],
                    "delivered_at": row[5]}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the delivery write failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
