"""Grok Bot egress driver (RealizationDriver + HMAC webhook delivery)."""
from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request

from ..surfaceadapter import RealizationDriver, SurfaceNotice
from .helpers import SIGNATURE_HEADER, SURFACE


def _canonical_json(payload: dict) -> bytes:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def sign_webhook_payload(
    body: bytes | str,
    secret: str,
    *,
    timestamp: int | None = None,
) -> tuple[str, int]:
    """Compute a Stripe-style HMAC-SHA256 signature header.

    Format: t=<unix_seconds>,v1=<hex_hmac_sha256> over f"{t}.{body}",
    matching Grok Bot's webhook routine set_sender_secret verification.
    """
    if not secret:
        raise ValueError("webhook signing secret must be non-empty")
    ts = int(time.time() if timestamp is None else timestamp)
    body_bytes = body.encode("utf-8") if isinstance(body, str) else bytes(body)
    signed = f"{ts}.".encode("utf-8") + body_bytes
    digest = hmac.new(
        secret.encode("utf-8"), signed, hashlib.sha256
    ).hexdigest()
    return f"t={ts},v1={digest}", ts


def verify_webhook_signature(
    body: bytes | str,
    secret: str,
    header: str,
    *,
    now: int | None = None,
    tolerance: int = 300,
) -> bool:
    """Verify a Stripe-style t=<unix>,v1=<hex> HMAC-SHA256 header."""
    if not header or not secret:
        return False
    parts: dict[str, str] = {}
    for segment in str(header).split(","):
        if "=" not in segment:
            continue
        key, val = segment.split("=", 1)
        parts[key.strip()] = val.strip()
    if "t" not in parts or "v1" not in parts:
        return False
    try:
        ts = int(parts["t"])
    except ValueError:
        return False
    if tolerance > 0:
        check_now = int(time.time() if now is None else now)
        if abs(check_now - ts) > tolerance:
            return False
    expected_header, _ = sign_webhook_payload(body, secret, timestamp=ts)
    expected_v1 = expected_header.split("v1=", 1)[1]
    return hmac.compare_digest(parts["v1"], expected_v1)


def post_signed_webhook(
    webhook_url: str,
    payload: dict,
    secret: str,
    *,
    signature_header: str = SIGNATURE_HEADER,
    timeout: float = 10.0,
    timestamp: int | None = None,
    opener=None,
) -> tuple[int, str]:
    """POST a JSON payload signed with HMAC-SHA256 to a Grok Bot webhook."""
    body = _canonical_json(payload)
    signature, _ = sign_webhook_payload(body, secret, timestamp=timestamp)
    req = urllib.request.Request(
        webhook_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            signature_header: signature,
        },
        method="POST",
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            status = int(getattr(resp, "status", 200))
            raw = resp.read()
            text = raw.decode("utf-8", errors="replace") if raw else ""
            return status, text
    except urllib.error.HTTPError as err:
        raw = err.read() if hasattr(err, "read") else b""
        text = raw.decode("utf-8", errors="replace") if raw else ""
        return int(err.code), text


class GrokBotRealization(RealizationDriver):
    """Outbound Surface Adapter driver for Grok Bot webhook routines."""

    surface = SURFACE

    def __init__(
        self,
        *,
        desk: str = "",
        webhook_url: str = "",
        secret: str = "",
        signature_header: str = SIGNATURE_HEADER,
    ):
        self.desk = str(desk or "").strip()
        self.webhook_url = str(webhook_url or "").strip()
        self.secret = str(secret or "")
        self.signature_header = signature_header

    def make_surface(self, event) -> SurfaceNotice | None:
        """Convert a domain Event or delivery dict into a SurfaceNotice."""
        if isinstance(event, dict):
            desk = str(event.get("desk") or "").strip()
            if self.desk and desk and desk != self.desk:
                return None
            refs = event.get("refs")
            refs_dict = dict(refs) if isinstance(refs, dict) else {}
            if "id" in event:
                refs_dict.setdefault("delivery_id", event["id"])
            if desk:
                refs_dict.setdefault("desk", desk)
            kind = str(event.get("kind") or "delivery")
            return SurfaceNotice(
                surface=SURFACE,
                kind=kind,
                event_type=f"delivery.{kind}",
                summary=str(event.get("summary") or ""),
                refs=refs_dict,
                target=desk or self.desk,
            )

        refs = dict(getattr(event, "refs", None) or {})
        desk = str(
            getattr(event, "sub_contact", "") or refs.get("desk") or ""
        ).strip()
        if self.desk and desk and desk != self.desk:
            return None
        return SurfaceNotice(
            surface=SURFACE,
            kind="notify",
            event_type=str(getattr(event, "type", "")),
            summary=str(getattr(event, "summary", "")),
            refs=refs,
            target=desk or self.desk,
        )

    def deliver_notice(
        self,
        notice: SurfaceNotice,
        *,
        timeout: float = 10.0,
        timestamp: int | None = None,
        opener=None,
    ) -> tuple[int, str]:
        """POST one realized notice to this driver's configured webhook."""
        if not self.webhook_url:
            raise ValueError("GrokBotRealization requires webhook_url")
        if not self.secret:
            raise ValueError("GrokBotRealization requires secret")
        return post_signed_webhook(
            self.webhook_url,
            notice.to_dict(),
            self.secret,
            signature_header=self.signature_header,
            timeout=timeout,
            timestamp=timestamp,
            opener=opener,
        )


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
) -> dict:
    """Relay undelivered deliveries rows for desk to its webhook.

    Each row is POSTed with a Stripe-style HMAC-SHA256 signature and marked
    delivered in deliveries ONLY after a 2xx HTTP response. The posted
    delivery carries the row's ask whole (GR #2448): what the delivery
    asks the addressed surface to take up, or None in the notice form.

    Keyed by a persona's address (GR #2271, slice 3), the read
    stands beside its desk form: with addressee named, the rows
    read are the undelivered rows standing in that persona's
    name — their addressee the key, at the desk the write
    resolved them to — so a routine taking deliveries addressed
    to its persona reads them in the persona's own name, the
    desk read standing as the routing resolution it reads
    through. The desk-keyed read stands unchanged where no
    address is named.
    """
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
            # The addressee (GR #2271, slice 2): the
            # enrolled surface or persona key the
            # delivery addresses, standing beside the
            # desk it was resolved to — the persona's
            # own name on its work, where one stands;
            # an address-less row is the crossing's
            # form and carries None.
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
                opener=opener,
            )
        except Exception as exc:
            failed.append({"id": int(row_id), "status": 0, "error": str(exc)})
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
            failed.append({
                "id": int(row_id),
                "status": status,
                "error": body[:200],
            })
    return {
        "desk": desk,
        "attempted": len(rows),
        "acked": acked,
        "failed": failed,
    }
