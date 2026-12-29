"""The serve's webhook wake targets for Grok Bot personas.

The deployment keeps one file beside the serve,
`<deployment>/grok-bot-webhooks.json` (mode 0600): per persona
key, the routine's webhook URL and the HMAC signing secret the
serve signs its wake POSTs with. The file stands on the
deployment's host only — never in the repo, never in the layer —
in the form the App's own settings stand in
`<deployment>/gameright-signal-app.json`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from gameright.core.surfacecredential import write_private

WEBHOOKS_FILENAME = "grok-bot-webhooks.json"

_KEY = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def webhooks_path(deployment) -> Path:
    return Path(deployment) / WEBHOOKS_FILENAME


def load_webhooks(path) -> dict[str, dict[str, str]]:
    """The registered personas: {key: {"webhook_url", "secret"}}.

    A missing file registers nobody. An entry missing its URL or
    its secret is left out rather than posted unsigned."""
    path = Path(path)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8") or "{}")
    personas = data.get("personas", {}) if isinstance(data, dict) else {}
    out: dict[str, dict[str, str]] = {}
    for key, entry in dict(personas).items():
        if not isinstance(entry, dict):
            continue
        url = str(entry.get("webhook_url") or "").strip()
        secret = str(entry.get("secret") or "").strip()
        if url and secret:
            out[str(key)] = {"webhook_url": url, "secret": secret}
    return out


def register_webhook(deployment, persona: str, webhook_url: str,
                     secret_file) -> Path:
    """Register (or replace) one persona's webhook in the
    deployment's file, keeping every other persona's entry.
    The secret is read from its file and never printed."""
    persona = str(persona or "").strip()
    webhook_url = str(webhook_url or "").strip()
    if not _KEY.match(persona):
        raise ValueError(
            "persona must be the persona's key, lowercase and "
            "hyphenated (for example graphpaw or bottie-boop)")
    if not webhook_url.startswith(("https://", "http://")):
        raise ValueError("webhook-url must be an http(s) URL")
    secret = Path(secret_file).read_text(encoding="utf-8").strip()
    if not secret:
        raise ValueError("the secret file is empty")
    path = webhooks_path(deployment)
    data: dict = {}
    if path.exists():
        loaded = json.loads(path.read_text(encoding="utf-8") or "{}")
        if isinstance(loaded, dict):
            data = loaded
    personas = dict(data.get("personas") or {})
    personas[persona] = {"webhook_url": webhook_url, "secret": secret}
    data["personas"] = personas
    write_private(path, data)
    return path
