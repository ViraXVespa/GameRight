from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def receive_cmd(ctx) -> tuple[str, dict]:
    """The Author's ingress route's caller (issue
    #2422, slice A): her message and the ref of the
    entry it was generated upon, run through the
    route (issue #1730) over the deployment's
    connection — the act that relays her word for
    the livestream puts it through the route in the
    same act, the processed row landing in
    sanitized_texts with its flags. The raw text
    stands whole at its origin and is never stored
    here. Until this caller stood, the route stood
    as a proved library with no caller feeding it.
    The gist stands in the route's extractive clause
    form unless --gist-model names a small local
    model, which the route then calls once for the
    message in the design's constrained form; a
    named model that cannot load fails the receive
    loudly — no silent fallback stands in the
    route. The DSN comes from --dsn, from a deployment
    that declares the domain layer, or from the DSN
    environment variable; it is never printed."""
    source_ref = str(getattr(ctx.args, "source_ref", "") or "").strip()
    text = str(getattr(ctx.args, "text", "") or "")
    gist_model = str(getattr(ctx.args, "gist_model", "") or "").strip()
    if not source_ref or not text.strip():
        return _emit(ctx, Found(
            lines=["the receive names its source ref "
                   "and its text: --source-ref carries "
                   "the ref of the entry the text was "
                   "generated upon (its home at its "
                   "origin — her GitHub comment or chat "
                   "message) and --text the message "
                   "itself, and the route refuses "
                   "without either"],
            status="FAIL", fields={"ok": False}))
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainingress import AuthorIngress, ModelGist

        gist = ModelGist(gist_model) if gist_model else None
        receipt = AuthorIngress(db, gist=gist).receive(source_ref, text)
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the receive failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
    if receipt.writes:
        lines = [
            f"the text stands received: row {receipt.row_id} "
            f"in sanitized_texts under {receipt.source_ref} — "
            f"flags {list(receipt.flags) or 'none'}, screened "
            f"{list(receipt.screened) or 'nothing'}; the domain "
            f"channel noticed inside the transaction and the "
            f"read layer's presentation trigger wakes on "
            f"the row"]
    else:
        lines = [
            f"the entry already stands received: row "
            f"{receipt.row_id} under {receipt.source_ref} — "
            f"a redelivery writes nothing and fires nothing, "
            f"the standing row is the record of that entry's "
            f"processing"]
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"ok": True, "row_id": receipt.row_id,
                "source_ref": receipt.source_ref,
                "flags": list(receipt.flags),
                "screened": list(receipt.screened),
                "writes": list(receipt.writes)}))
