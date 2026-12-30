"""CLI handlers for Grok Bot Surface Adapter setup and observations."""
from __future__ import annotations

from pathlib import Path

from gameright.core import surfacecredential as cred
from gameright.core.found import Found

from ..grokbotdriver import (
    SURFACE,
    push_observation,
    run_grok_bot_setup,
)
from .common import _emit


def grok_bot_setup_cmd(ctx) -> tuple[str, dict]:
    """Generate a 0600 HMAC secret and setup bundle for a Grok Bot desk."""
    desk = str(getattr(ctx.args, "desk", None) or "").strip()
    serve_url = str(getattr(ctx.args, "serve_url", None) or "").strip()
    if not desk or not serve_url:
        return _emit(ctx, Found(
            lines=["both --desk and --serve-url are required"],
            status="FAIL",
            fields={"ok": False},
        ))
    out_dir = getattr(ctx.args, "out_dir", None) or str(Path.cwd())
    webhook_url = str(getattr(ctx.args, "webhook_url", None) or "").strip()
    secret_file = getattr(ctx.args, "secret_file", None) or None
    try:
        result = run_grok_bot_setup(
            desk=desk,
            serve_url=serve_url,
            out_dir=out_dir,
            webhook_url=webhook_url,
            secret_file=secret_file,
        )
    except ValueError as exc:
        return _emit(ctx, Found(
            lines=[str(exc)],
            status="FAIL",
            fields={"ok": False, "error": str(exc)},
        ))
    secret_note = (
        "generated (0600)" if result["secret_created"] else "preserved (0600)"
    )
    lines = [
        f"grok-bot driver bundle written: {result['bundle_path']}",
        f"HMAC secret {secret_note}: {result['secret_file']}",
    ]
    lines.append(f"sign in on the Grok Bot machine: gameright signal surface-setup "
                 f"--surface {SURFACE} --serve-url {serve_url} --client-id <gameright-signal client ID>")
    if not result["webhook_configured"]:
        lines.append(
            "next: set house_relay_target.webhook_url once the Grok Bot "
            "webhook routine is created, and load secret_file via "
            "UpdateRoutine set_sender_secret"
        )
    return _emit(ctx, Found(
        lines=lines,
        status="PASS",
        fields={"ok": True, **result},
    ))


def observe_cmd(ctx) -> tuple[str, dict]:
    """Push one surface observation to POST <serve-url>/observations."""
    serve_url = str(getattr(ctx.args, "serve_url", None) or "").strip()
    desk = str(getattr(ctx.args, "desk", None) or "").strip()
    worker = str(getattr(ctx.args, "worker", None) or "").strip()
    kind = str(getattr(ctx.args, "kind", None) or "").strip()
    if not worker or not kind:
        return _emit(ctx, Found(
            lines=["--worker and --kind are required"],
            status="FAIL",
            fields={"ok": False},
        ))
    try:
        config, signed = cred.signed_headers(getattr(ctx.args, "surface", None))
    except cred.CredentialProblem as exc:
        return _emit(ctx, Found(lines=[str(exc)], status="FAIL", fields={"ok": False}))
    serve_url = serve_url or config["serve_url"]
    summary = str(getattr(ctx.args, "summary", None) or "")
    label = str(getattr(ctx.args, "label", None) or "")
    source_key = str(getattr(ctx.args, "source_key", None) or "")
    issue_ref = str(getattr(ctx.args, "issue_ref", None) or "")
    try:
        status, data = push_observation(
            serve_url=serve_url,
            signed=signed,
            desk=desk,
            worker=worker,
            kind=kind,
            summary=summary,
            label=label,
            source_key=source_key,
            issue_ref=issue_ref,
        )
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"observation push failed: {exc}"],
            status="FAIL",
            fields={"ok": False, "error": str(exc)},
        ))
    ok = 200 <= status < 300
    line = (
        f"observation {kind} for {worker} -> HTTP {status} "
        f"(accepted={data.get('accepted', 0)}, "
        f"duplicates={data.get('duplicates', 0)})"
        if ok
        else f"observation refused -> HTTP {status}: {data.get('error', '')}"
    )
    return _emit(ctx, Found(
        lines=[line],
        status="PASS" if ok else "FAIL",
        # The reporter's finish takes status positionally, so no
        # field may be named "status": this command's fields carried
        # the HTTP code under that name (and the serve's payload
        # carries its own "status" key), so every successful push
        # crashed the command on its way out (GR #2287). The HTTP
        # code stands as http_status; the payload's other keys ride.
        fields={"ok": ok, "http_status": status,
                **{k: v for k, v in data.items()
                   if k not in ("ok", "status")}},
    ))


def grok_bot_webhook_cmd(ctx) -> tuple[str, dict]:
    """Register one Grok Bot persona's webhook in the deployment's
    0600 webhooks file, which the serve reads to send its wakes."""
    from ..grokbotdriver.webhooks import register_webhook

    deployment = str(getattr(ctx.args, "deployment", None) or "").strip()
    persona = str(getattr(ctx.args, "persona", None) or "").strip()
    webhook_url = str(getattr(ctx.args, "webhook_url", None) or "").strip()
    secret_file = str(getattr(ctx.args, "secret_file", None) or "").strip()
    if not (deployment and persona and webhook_url and secret_file):
        return _emit(ctx, Found(
            lines=["--deployment, --persona, --webhook-url and "
                   "--secret-file are all required"],
            status="FAIL",
            fields={"ok": False},
        ))
    try:
        path = register_webhook(deployment, persona, webhook_url, secret_file)
    except (ValueError, OSError) as exc:
        return _emit(ctx, Found(
            lines=[str(exc)],
            status="FAIL",
            fields={"ok": False, "error": str(exc)},
        ))
    return _emit(ctx, Found(
        lines=[f"webhook registered for persona {persona} in {path} (0600)",
               "the running serve reads the file on its next wake; "
               "restart it to send this persona's pending deliveries now"],
        status="PASS",
        fields={"ok": True, "persona": persona, "webhooks_file": str(path)},
    ))
