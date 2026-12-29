from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect, _relay_dsn


def deliver_cmd(ctx) -> tuple[str, dict]:
    """The addressed delivery's standing write
    (issue #2269): a surface addresses one
    delivery row to an enrolled surface or
    persona key — the row's desk is the address's
    routing resolution, the egress listener's
    pending set is the table read by that desk,
    and this is the write that stands a row
    in it by machinery, where before it the only
    route was a hand-written row. The row's shape
    is the consumers' own; the read layer's
    presentation trigger wakes the addressed
    desk's listener on the insert. The row carries
    its sender (GR #2271, slice 1) where the caller
    stands configured as a surface: the surface
    configuration's own key, resolved against the
    surfaces table by the write and refused whole
    when the key does not stand enrolled — never a
    name typed as the sender. The row carries its
    addressee (GR #2271, slice 2) where the caller
    names one with --to: the enrolled surface or
    persona key the delivery addresses, resolved
    by the write to its standing listener's desk
    and refused whole when the key does not stand
    enrolled. The desk-addressed write form
    stands retired at the crossing's end (issue
    #2271, slice 4): the write names its address
    with --to, or derives it from the delivery it
    answers with --reply-to, and refuses with
    neither.
    --ask carries what the delivery asks its
    addressed surface to take up, in plain words
    (issue #2448); no --ask carries the notice
    form — the delivery asks for nothing and is
    filed quietly by design — and the write's
    answer names the form the row stands in.
    --reply-to carries the reply form (issue
    #2271, slice 3): the id of the delivery this
    one answers — the write derives the reply's
    address from the original row's sender and
    stands the original's id in the reply's refs,
    so the answer stands as its own delivery to
    the surface that spoke; an original standing
    as no row or standing sender-less refuses the
    write whole, in plain words. The
    DSN comes from --dsn, from a deployment that
    declares the domain layer, or from the DSN
    environment variable; it is never printed.
    The route the write takes (GR #2759): a DSN
    standing takes the direct form above, untouched.
    With no DSN standing, a serve URL named — by
    --serve-url, or by the surface configuration
    --surface names (its serve_url) — takes the
    signed route instead: the write travels as a
    signed POST to the serve's /deliveries, the body
    carrying no sender, and the serve takes the
    sender from the verified presentation. With
    neither standing, the write answers with the
    standing DSN refusal. An ambient configuration
    the caller did not name routes nothing: the
    write's route is the caller's declared form."""
    addressee = str(getattr(ctx.args, "to", "") or "").strip()
    reply_text = str(
        getattr(ctx.args, "reply_to", "") or "").strip()
    reply_to = None
    if reply_text:
        try:
            reply_to = int(reply_text)
        except ValueError:
            return _emit(ctx, Found(
                lines=["--reply-to carries the answered "
                       "delivery's id, a whole number, "
                       "and this text does not parse as "
                       "one — the write refuses it "
                       "whole"],
                status="FAIL", fields={"ok": False}))
    summary = str(getattr(ctx.args, "summary", "") or "").strip()
    ask = str(getattr(ctx.args, "ask", "") or "").strip() or None
    kind = str(getattr(ctx.args, "kind", "") or "").strip() \
        or "desk.notice"
    if (not addressee and reply_to is None) \
            or not summary:
        return _emit(ctx, Found(
            lines=["the delivery names its address and "
                   "its summary: --to carries the "
                   "enrolled surface or persona key it "
                   "addresses, --reply-to the delivery "
                   "it answers (its address derived "
                   "from that row's sender), and "
                   "--summary the notice itself, and "
                   "the write refuses without an "
                   "address and a summary"],
            status="FAIL", fields={"ok": False}))
    # The sender (GR #2271, slice 1): the surface
    # speaking, taken from the caller's own surface
    # configuration — the identity the caller stands
    # configured as on this machine, never a name
    # typed as the sender. Where a configuration was
    # named and cannot be read, the write refuses in
    # plain words; where none stands at all, the
    # write stands sender-less.
    # A resolved key the layer does not hold
    # enrolled is refused by the write itself.
    from gameright.core.surfacecredential import (
        CredentialProblem, load as load_surface)

    named = str(getattr(ctx.args, "surface", "") or "").strip()
    sender = None
    try:
        _path, config = load_surface(named or None)
        sender = str(config.get("surface") or "") or None
    except CredentialProblem as exc:
        if named:
            return _emit(ctx, Found(
                lines=[f"the named surface configuration "
                       f"cannot stand as the sender: {exc}"],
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
    if not _relay_dsn(ctx):
        served = _deliver_via_serve(
            ctx, kind, summary, refs, sender_config=named,
            ask=ask, addressee=addressee or None,
            reply_to=reply_to)
        if served is not None:
            return served
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite.deliveries import (
            UnaddressedDelivery, UnanswerableDelivery,
            UnenrolledAddress, UnenrolledSender,
            write_delivery)

        row = write_delivery(db, kind, summary,
                             refs, sender=sender, ask=ask,
                             addressee=addressee or None,
                             reply_to=reply_to)
        db.commit()
        form = "ask carried" if row[7] else "notice form, no ask"
        row_refs = row[4] if isinstance(row[4], dict) else {}
        answered = row_refs.get("reply_to")
        return _emit(ctx, Found(
            lines=[f"the delivery stands addressed: "
                   f"row {row[0]} to desk {row[1]}, "
                   f"kind {row[2]}"
                   + (f", from {row[6]}" if row[6] else "")
                   + (f", addressed to {row[8]}" if row[8]
                      else "")
                   + (f", answering delivery {answered}"
                      if answered is not None else "")
                   + f", {form} — standing in its "
                   f"pending set until its listener's "
                   f"ack marks it delivered"],
            status="PASS",
            fields={"ok": True, "delivery_id": row[0],
                    "desk": row[1], "kind": row[2],
                    "sender": row[6],
                    "ask": row[7],
                    "form": "ask" if row[7] else "notice",
                    "addressee": row[8],
                    "reply_to": answered,
                    "delivered_at": row[5]}))
    except (UnenrolledSender, UnenrolledAddress,
            UnanswerableDelivery, UnaddressedDelivery) as exc:
        db.rollback()
        return _emit(ctx, Found(
            lines=[str(exc)],
            status="FAIL", fields={"ok": False}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the delivery write failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()


def _deliver_via_serve(ctx, kind, summary, refs, *,
                       sender_config, ask, addressee, reply_to):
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
