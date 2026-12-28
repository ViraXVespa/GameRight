"""Automatic setup bundle and observation push client for Grok Bot."""
from __future__ import annotations

import json
import os
import secrets
import urllib.error
import urllib.request
from pathlib import Path

from gameright.core.surfacecredential import SURFACE_HEADER, VERIFIER_HEADER
from ..deliveries import actuator_prompt
from .helpers import SIGNATURE_HEADER, SURFACE, normalize_observation

BUNDLE_FILENAME = "grok-bot-driver.json"


def ensure_hmac_secret(secret_file: str | Path) -> tuple[Path, bool]:
    """Ensure a 0600 HMAC signing secret file exists without returning it."""
    path = Path(secret_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 0:
        os.chmod(path, 0o600)
        return path, False
    secret_value = secrets.token_hex(32)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, (secret_value + "\n").encode("utf-8"))
    finally:
        os.close(fd)
    os.chmod(path, 0o600)
    return path, True


def build_setup_bundle(
    *,
    desk: str,
    serve_url: str,
    secret_file: str | Path,
    webhook_url: str = "",
    signature_header: str = SIGNATURE_HEADER,
    credential: str = "github-device",
) -> dict:
    """Build the machine-readable setup bundle for one Grok Bot desk."""
    base = serve_url.rstrip("/")
    secret_path = str(Path(secret_file))
    return {
        "schema_version": 1,
        "surface": SURFACE,
        "desk": desk,
        "serve": {
            "base_url": base,
            "observations_url": f"{base}/observations",
            "events_url": f"{base}/events",
            "deliveries_url": f"{base}/deliveries?desk={desk}",
            "deliveries_ack_url": f"{base}/deliveries/ack",
            "state_url": f"{base}/state",
            "claims_url": f"{base}/claims",
            "surface_header": SURFACE_HEADER,
            "verifier_header": VERIFIER_HEADER,
            "credential": credential,
            "sign_in": f"gameright signal surface-setup --surface {SURFACE} --serve-url {base} --client-id <gameright-signal client ID>",
        },
        "grok_bot_routine": {
            "trigger": {"type": "webhook"},
            "signature_header": signature_header,
            "signature_format": "t=<unix_seconds>,v1=<hex_hmac_sha256>",
            "signed_payload": "<t>.<raw_json_body>",
            "secret_file": secret_path,
            "setup_note": (
                "Load the secret from secret_file into UpdateRoutine "
                "set_sender_secret; never print or commit the secret."
            ),
            "prompt_intent": actuator_prompt(desk),
        },
        "house_relay_target": {
            "desk": desk,
            "surface": SURFACE,
            "webhook_url": webhook_url,
            "secret_file": secret_path,
            "signature_header": signature_header,
            "ack_after_2xx": True,
        },
    }


def run_grok_bot_setup(
    *,
    desk: str,
    serve_url: str,
    out_dir: str | Path,
    webhook_url: str = "",
    secret_file: str | Path | None = None,
    signature_header: str = SIGNATURE_HEADER,
    credential: str = "github-device",
) -> dict:
    """Generate the 0600 HMAC secret file and grok-bot-driver.json bundle."""
    desk = str(desk or "").strip()
    serve_url = str(serve_url or "").strip()
    if not desk:
        raise ValueError("desk must be non-empty")
    if not serve_url:
        raise ValueError("serve_url must be non-empty")
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    sec_path = Path(secret_file) if secret_file else out_path / f"{desk}.hmac.secret"
    resolved_secret, created = ensure_hmac_secret(sec_path)
    bundle = build_setup_bundle(
        desk=desk,
        serve_url=serve_url,
        secret_file=resolved_secret,
        webhook_url=str(webhook_url or "").strip(),
        signature_header=signature_header,
        credential=credential,
    )
    bundle_path = out_path / BUNDLE_FILENAME
    bundle_path.write_text(
        json.dumps(bundle, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {
        "desk": desk,
        "bundle_path": str(bundle_path),
        "secret_file": str(resolved_secret),
        "secret_created": created,
        "webhook_configured": bool(str(webhook_url or "").strip()),
    }


def build_observation_payload(
    *,
    desk: str,
    worker: str,
    kind: str,
    summary: str = "",
    label: str = "",
    source_key: str = "",
    issue_ref: str = "",
    occurred_at: float | None = None,
    refs: dict | None = None,
    surface: str = "",
) -> dict:
    """Validate and format an observation payload for POST /observations."""
    raw = {
        "desk": desk,
        "worker": worker,
        "kind": kind,
        "summary": summary,
        "label": label,
        "source_key": source_key,
        "issue_ref": issue_ref,
        "refs": dict(refs or {}),
    }
    if occurred_at is not None:
        raw["occurred_at"] = occurred_at
    event = normalize_observation(raw, default_desk=desk, surface=surface)
    return {
        "kind": kind.strip().lower(),
        "worker": event.worker,
        "desk": event.sub_contact,
        "summary": event.summary,
        "label": event.label,
        "source_key": event.source_key if (source_key or desk) else "",
        "occurred_at": event.occurred_at,
        "refs": event.refs,
    }


def push_observation(
    *,
    serve_url: str,
    signed: dict,
    desk: str,
    worker: str,
    kind: str,
    summary: str = "",
    label: str = "",
    source_key: str = "",
    issue_ref: str = "",
    occurred_at: float | None = None,
    refs: dict | None = None,
    timeout: float = 10.0,
    opener=None,
) -> tuple[int, dict]:
    """Push one validated observation to POST <serve_url>/observations."""
    if not signed:
        raise ValueError("a surface's signed headers are required to push observations")
    payload = build_observation_payload(
        desk=desk,
        worker=worker,
        kind=kind,
        summary=summary,
        label=label,
        source_key=source_key,
        issue_ref=issue_ref,
        occurred_at=occurred_at,
        refs=refs,
        surface=signed.get(SURFACE_HEADER, ""),
    )
    url = serve_url.rstrip("/") + "/observations"
    body = json.dumps(payload, sort_keys=True).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            **signed,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            status = int(getattr(resp, "status", 200))
            data = json.loads(resp.read().decode("utf-8") or "{}")
            return status, data
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(raw) if raw else {}
        except ValueError:
            data = {"error": raw}
        return int(err.code), data
