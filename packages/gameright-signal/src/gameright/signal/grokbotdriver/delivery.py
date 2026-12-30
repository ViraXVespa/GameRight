"""Sending pending deliveries as signed Grok Bot webhook wakes."""
from __future__ import annotations

import json

from .helpers import SIGNATURE_HEADER, SURFACE
from .wakeretry import RetryAfterCapture, failure_item


def _decode_refs(value) -> dict:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except ValueError:
            return {}
    return {}


def deliver_pending(
    db,
    desk: str,
    webhook_url: str,
    secret: str,
    *,
    signature_header: str = SIGNATURE_HEADER,
    timeout: float = 10.0,
    opener=None,
    addressee: str | None = None,
    stop_on_failure: bool = False,
) -> dict:
    """Relay undelivered deliveries rows for desk to its webhook.

    Each row is POSTed with a Stripe-style HMAC-SHA256 signature and marked
    delivered in deliveries ONLY after a 2xx HTTP response. The posted
    delivery carries the row's ask whole (GR #2448): what the delivery
    asks the addressed surface to take up, or None in the notice form.

    With addressee named (GR #2271, slice 3), the rows read are
    the undelivered rows standing in that persona's name; without
    it, the rows are read by desk. With stop_on_failure, the first
    failed POST ends the drain and leaves the rest pending.

    """
    from .realization import GrokBotRealization, post_signed_webhook

    if addressee is not None:
        rows = db.execute(
            "SELECT id, desk, kind, summary, ask, refs, created_at,"
            " addressee"
            " FROM deliveries WHERE addressee = %s"
            " AND delivered_at IS NULL"
            " ORDER BY id",
            (addressee,),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT id, desk, kind, summary, ask, refs, created_at,"
            " addressee"
            " FROM deliveries WHERE desk = %s AND delivered_at IS NULL"
            " ORDER BY id",
            (desk,),
        ).fetchall()
    realizer = GrokBotRealization(
        desk=desk,
        webhook_url=webhook_url,
        secret=secret,
        signature_header=signature_header,
    )
    acked: list[int] = []
    failed: list[dict] = []
    capture = RetryAfterCapture(opener)
    for row_id, row_desk, kind, summary, ask, refs_raw, created_at, \
            addressee in rows:
        refs = _decode_refs(refs_raw)
        created_ts = (
            created_at.timestamp()
            if hasattr(created_at, "timestamp")
            else created_at
        )
        delivery = {
            "id": int(row_id),
            "desk": str(row_desk),
            "kind": str(kind),
            "summary": str(summary or ""),
            "ask": str(ask) if ask else None,
            "refs": refs,
            "created_at": created_ts,
            "addressee": str(addressee) if addressee else None,
        }
        notice = realizer.make_surface(delivery)
        if notice is None:
            continue
        payload = {
            "surface": SURFACE,
            "desk": str(row_desk),
            "delivery": delivery,
            "notice": notice.to_dict(),
        }
        try:
            status, body = post_signed_webhook(
                webhook_url,
                payload,
                secret,
                signature_header=signature_header,
                timeout=timeout,
                opener=capture,
            )
        except Exception as exc:
            failed.append({"id": int(row_id), "status": 0, "error": str(exc)})
            if stop_on_failure:
                break
            continue
        if 200 <= status < 300:
            db.execute(
                "UPDATE deliveries SET delivered_at = now()"
                " WHERE id = %s AND desk = %s AND delivered_at IS NULL",
                (int(row_id), str(row_desk)),
            )
            db.commit()
            acked.append(int(row_id))
        else:
            failed.append(failure_item(
                int(row_id), status, body, capture.retry_after))
        if failed and stop_on_failure:
            # The receiver refused or deferred this persona:
            # later rows stay pending with it, in order.
            break
    return {
        "desk": desk,
        "attempted": len(rows),
        "acked": acked,
        "failed": failed,
    }
