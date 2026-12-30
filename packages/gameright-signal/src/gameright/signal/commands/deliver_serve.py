from __future__ import annotations
from gameright.core.found import Found
from .common import _emit


def deliver_via_serve(ctx, kind, summary, refs, *,
                       sender_config, ask, addressee, reply_to,
                       persona=None):
    """The signed serve route (GR #2759), taken when
    no DSN stands and a serve URL is named — by
    --serve-url, or by the surface configuration
    --surface names (its serve_url). Returns the
    command's answer, or None when no serve URL is
    named (the caller then answers with the standing
    DSN refusal). The write travels as a signed POST
    to the serve's /deliveries under the caller's
    surface credential; the body carries no sender —
    the serve takes the sender from the verified
    presentation — and the row stands through the
    same write the direct form uses, so a reply's
    address derives from the original row's sender
    exactly as the direct form derives it."""
    from gameright.core.surfacecredential import (
        CredentialProblem, load as load_surface,
        signed_headers)

    base = str(getattr(ctx.args, "serve_url", "")
               or "").strip()
    if not base and sender_config:
        try:
            _path, config = load_surface(sender_config)
        except CredentialProblem as exc:
            return _emit(ctx, Found(
                lines=[f"the named surface configuration "
                       f"cannot stand: {exc}"],
                status="FAIL", fields={"ok": False}))
        base = str(config.get("serve_url") or "").strip()
    if not base:
        return None
    try:
        _config, signed = signed_headers(
            sender_config or None)
    except CredentialProblem as exc:
        return _emit(ctx, Found(
            lines=[f"the surface credential cannot "
                   f"sign the write: {exc}"],
            status="FAIL", fields={"ok": False}))
    from ..publish.domain_serve_handler import post_delivery

    body = {"kind": kind, "summary": summary, "refs": refs}
    if ask:
        body["ask"] = ask
    if addressee:
        body["to"] = addressee
    if reply_to is not None:
        body["reply_to"] = reply_to
    if persona:
        # The persona sender (GR #2759, defect 2):
        # the name travels in the body as a term for
        # the serve to verify against its registry's
        # host relation — the serve believes its own
        # record, not the name — and the row's sender
        # stands as the persona only where that
        # relation holds for the presenting surface.
        body["persona"] = persona
    try:
        row = post_delivery(base, signed, body)
    except RuntimeError as exc:
        return _emit(ctx, Found(
            lines=[str(exc)], status="FAIL",
            fields={"ok": False}))
    form = "ask carried" if row.get("ask") else \
        "notice form, no ask"
    lines = [
        f"the delivery stands addressed: row {row.get('id')} "
        f"to desk {row.get('desk')}, kind {row.get('kind')}"
        + (f", from {row.get('sender')}"
           if row.get("sender") else "")
        + (f", addressed to {row.get('addressee')}"
           if row.get("addressee") else "")
        + (f", answering delivery {reply_to}"
           if reply_to is not None else "")
        + f", {form} — written through the serve at "
        f"{base.rstrip('/')} (the signed route), standing "
        f"in its pending set until its listener's ack "
        f"marks it delivered"]
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"ok": True, "delivery_id": row.get("id"),
                "desk": row.get("desk"),
                "kind": row.get("kind"),
                "sender": row.get("sender"),
                "ask": row.get("ask"),
                "form": "ask" if row.get("ask") else "notice",
                "addressee": row.get("addressee"),
                "reply_to": reply_to,
                "delivered_at": row.get("delivered_at"),
                "via": "serve"}))
