"""Surface setup on the surface's machine and enrolment on the deployment."""
from __future__ import annotations

import sys
from pathlib import Path

from gameright.core import surfacecredential as cred
from gameright.core.found import Found

from ..setup import load_deployment
from ..surfaceadapter import known_surfaces
from ..surfaceauth import SurfaceRegistry
from ..surfaceauth import setup as surfacesetup
from ..surfaceauth.registry import FILENAME
from .common import _emit, _split


def _arg(ctx, name: str) -> str:
    return str(getattr(ctx.args, name, None) or "").strip()


def _fail(ctx, text: str):
    return _emit(ctx, Found(lines=[text], status="FAIL", fields={"ok": False}))


def registry_path(deployment: str, config: dict) -> Path:
    declared = config.get("surfaces")
    if not declared:
        return Path(deployment) / FILENAME
    path = Path(declared)
    return path if path.is_absolute() else Path(deployment) / path


def surface_setup_cmd(ctx) -> tuple[str, dict]:
    surface = _arg(ctx, "surface")
    if not surface:
        return _emit(ctx, Found(lines=["surfaces: " + ", ".join(known_surfaces())],
                                status="INFO", fields={"surfaces": ", ".join(known_surfaces())}))
    serve_url = _arg(ctx, "serve_url")
    if not serve_url:
        return _fail(ctx, "name the serve (--serve-url)")
    try:
        path, config = surfacesetup.declare(
            surface, serve_url, desk=_arg(ctx, "desk"), client_id=_arg(ctx, "client_id"),
            credential=_arg(ctx, "credential"), out=_arg(ctx, "out"))
        lines = [f"{surface}: {config['shape']} surface, desk {config['desk']}, "
                 f"credential {config['credential']}", f"configuration: {path}"]
        lines += surfacesetup.sign_in(path, config, say=lambda s: print(s, file=sys.stderr, flush=True))
    except (ValueError, cred.CredentialProblem) as exc:
        return _fail(ctx, str(exc))
    return _emit(ctx, Found(lines=lines, status="PASS", fields={
        "ok": True, "surface": surface, "desk": config["desk"],
        "credential": config["credential"], "config": str(path)}))


def surface_cmd(ctx) -> tuple[str, dict]:
    action = _arg(ctx, "action") or "list"
    surface = _arg(ctx, "surface")
    if action == "app":
        if not surface:
            return _fail(ctx, "name the surface (--surface)")
        try:
            lines = surfacesetup.app_registration(surface)
        except ValueError as exc:
            return _fail(ctx, str(exc))
        return _emit(ctx, Found(lines=lines, status="INFO", fields={"surface": surface}))
    deployment = _arg(ctx, "deployment")
    if not deployment:
        return _fail(ctx, "name the deployment (--deployment DIR)")
    config = load_deployment(deployment)
    registry = SurfaceRegistry(registry_path(deployment, config))
    try:
        if action == "enroll":
            secret_file = _arg(ctx, "client_secret_file")
            secret = Path(secret_file).expanduser().read_text(encoding="utf-8").strip() if secret_file else ""
            entry = surfacesetup.enroll(
                registry, surface, desk=_arg(ctx, "desk"), credential=_arg(ctx, "credential"),
                client_id=_arg(ctx, "client_id"), client_secret=secret,
                owner=_arg(ctx, "owner") or (config.get("principal_login", "") if secret else ""),
                subject=_arg(ctx, "subject"), audience=_arg(ctx, "audience").rstrip("/"),
                repos=_split(_arg(ctx, "repos")))
            return _emit(ctx, Found(lines=[f"enrolled {surface} ({entry['credential']}, desk {entry['desk']})"],
                                    status="PASS", fields={"ok": True, "surface": surface}))
        if action == "revoke":
            gone = registry.revoke(surface)
            return _emit(ctx, Found(lines=[f"revoked {surface}: {gone}"],
                                    status="PASS" if gone else "FAIL", fields={"revoked": gone}))
        if action != "list":
            return _fail(ctx, "action is enroll, revoke, list or app")
        entries = registry.entries()
    except (OSError, ValueError, cred.CredentialProblem) as exc:
        return _fail(ctx, str(exc))
    lines = [f"{n}: {e['shape']}, desk {e['desk']}, {e['credential']}" for n, e in sorted(entries.items())]
    return _emit(ctx, Found(lines=lines or ["no surfaces enrolled"], status="INFO",
                            fields={"surfaces": ", ".join(sorted(entries))}))
