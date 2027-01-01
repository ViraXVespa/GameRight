from __future__ import annotations
from datetime import datetime
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def author_land_cmd(ctx) -> tuple[str, dict]:
    """The Author ingress landing act (GR #3039):
    land one observed interaction of a user's — the
    Author's own supply — through the write side's
    gated form, or, with no interaction named, read
    the subject's presence standing back.

    With an interaction named (its surface, the
    moment its source states, its source, and the
    interaction's own identity in that source), the
    act lands it through ``user_interactions``'
    writer: the subject is validated at ingress as a
    user-kind identity and refused in plain words
    where it is not — a landing that would mint a
    worker refuses at the boundary — and the write
    dedupes on the interaction's own identity, so a
    re-landing answers that the row already stands
    and writes nothing. No content lands: the call
    carries the act's metadata alone, and the
    interaction's body stays in its own record. The
    callers are the ingress drivers observing the
    user's acts and the on-need pull's woken agent,
    whose bounded read of the runtime record lands
    the gap's observations through this same form —
    the pull is a caller of the writer, not a second
    writer.

    With no interaction named, the command is the
    presence read: the subject's standing presence
    rows from the derivation over the interactions
    record (standing_user_presence) — the latest act
    per surface and desk, its moment and its source
    — or the named absence where no observation
    stands landed. The DSN comes from --dsn, from a
    deployment that declares the domain layer, or
    from the DSN environment variable; it is never
    printed."""
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        args = ctx.args
        subject = str(getattr(args, "subject", "") or "")
        source_ref = str(getattr(args, "source_ref", "") or "")
        if not source_ref:
            rows = db.execute(
                "SELECT surface, desk, last_act, at, source"
                " FROM standing_user_presence"
                " WHERE \"user\" = COALESCE("
                "   (SELECT login FROM surfaces"
                "     WHERE key = %s), %s)"
                " ORDER BY at DESC",
                (subject, subject)).fetchall()
            lines = [
                f"{subject}: {surface}"
                + (f" / {desk}" if desk else "")
                + f" — last act {last_act} at {at}"
                  f" (source {source})"
                for surface, desk, last_act, at, source
                in rows
            ]
            if not lines:
                lines = [
                    f"{subject}: no observation stands"
                    " landed — the presence expectation"
                    " stands unmet for this subject"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True, "rows": len(rows)}))
        from .. import domainwrite

        acted_raw = str(getattr(args, "acted_at", "") or "")
        try:
            acted_at = datetime.fromisoformat(
                acted_raw.replace("Z", "+00:00"))
        except ValueError:
            return _emit(ctx, Found(
                lines=[f"the act's moment {acted_raw!r} is"
                       " not a moment the source can state"
                       " — an ISO timestamp is the form"],
                status="FAIL", fields={"ok": False}))
        if acted_at.tzinfo is None:
            return _emit(ctx, Found(
                lines=["the act's moment carries no zone"
                       " — the source states its moment"
                       " whole, zone included"],
                status="FAIL", fields={"ok": False}))
        desk = str(getattr(args, "desk", "") or "") or None
        writer = domainwrite.DomainWriter(db)
        try:
            writes = writer.user_interaction(
                subject,
                str(getattr(args, "surface", "") or ""),
                desk,
                acted_at,
                str(getattr(args, "source", "") or ""),
                source_ref)
        except ValueError as refused:
            return _emit(ctx, Found(
                lines=[f"the landing is refused: {refused}"],
                status="FAIL", fields={"ok": False}))
        if writes:
            return _emit(ctx, Found(
                lines=[f"landed: {subject} on"
                       f" {getattr(args, 'surface', '')}"
                       f" at {acted_raw} —"
                       f" {source_ref} stands in"
                       " user_interactions"],
                status="PASS",
                fields={"ok": True, "landed": True}))
        return _emit(ctx, Found(
            lines=[f"already standing: {source_ref} stands"
                   " in user_interactions — the re-landing"
                   " wrote nothing"],
            status="PASS",
            fields={"ok": True, "landed": False}))
    finally:
        db.close()
