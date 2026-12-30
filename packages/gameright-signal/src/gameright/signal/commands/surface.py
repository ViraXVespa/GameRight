"""Surface setup on the surface's machine and enrolment on the deployment."""
from __future__ import annotations

import sys
from pathlib import Path

from gameright.core import surfacecredential as cred
from gameright.core.found import Found

from ..setup import load_deployment
from ..surfaceauth import SurfaceRegistry
from ..surfaceauth import setup as surfacesetup
from ..surfaceauth.registry import APP_NAME, SECRET_FILENAME, SurfaceRows, app_path, load_app, save_app
from .common import _emit


def _arg(ctx, name: str) -> str:
    return str(getattr(ctx.args, name, None) or "").strip()


def _fail(ctx, text: str):
    return _emit(ctx, Found(lines=[text], status="FAIL", fields={"ok": False}))


def _registry(deployment: str, config: dict) -> SurfaceRegistry:
    import psycopg

    dsn = config.get("domain")
    if not dsn:
        raise ValueError("the deployment declares no domain layer")
    return SurfaceRegistry(SurfaceRows(lambda: psycopg.connect(dsn)), app_path(deployment))


def surface_setup_cmd(ctx) -> tuple[str, dict]:
    surface = _arg(ctx, "surface")
    if not surface:
        names = ", ".join(surfacesetup.known_surfaces())
        return _emit(ctx, Found(lines=["surfaces: " + names], status="INFO", fields={"surfaces": names}))
    serve_url = _arg(ctx, "serve_url")
    if not serve_url:
        return _fail(ctx, "name the serve (--serve-url)")
    declare_for = _arg(ctx, "declare_for")
    try:
        path, config = surfacesetup.declare(
            surface, serve_url, client_id=_arg(ctx, "client_id"),
            credential=_arg(ctx, "credential"), out=_arg(ctx, "out"))
        lines = [f"{surface}: credential {config['credential']}", f"configuration: {path}"]
        lines += surfacesetup.sign_in(path, config, say=lambda s: print(s, file=sys.stderr, flush=True))
        declared = None
        if declare_for:
            # The self-declaration (GR #2795): the
            # helper form of the setup — the sign-in
            # above is the presentation the declaration
            # is made under, and the serve enrols the
            # instance over the row it writes.
            declared = surfacesetup.declare_at_serve(
                path, config, type_name=_arg(ctx, "declare_type"),
                mode=_arg(ctx, "mode"), primary=declare_for,
                display_name=_arg(ctx, "display_name"))
            relation = declared.get("relation") or {}
            lines.append(
                f"{surface} stands enrolled, working as {relation.get('mode', '')}"
                f" for {relation.get('primary', '')} — its desk-for relation"
                " stands in the registry as data.")
        # The credential bundle (GR #2464): the
        # supply the Author ruled part of any surface
        # install, drawn after the sign-in — and after
        # the self-declaration where one stands, since
        # the declaration is what stands the row the
        # receipt's presentation verifies against. A
        # serve that refuses it fails the setup loudly:
        # a store left unprovisioned is a sign-in that
        # dies at its first refresh, which is the
        # defect this act exists to close.
        lines += surfacesetup.provision(path, config)
    except (ValueError, RuntimeError, cred.CredentialProblem) as exc:
        return _fail(ctx, str(exc))
    fields = {"ok": True, "surface": surface, "credential": config["credential"],
              "config": str(path)}
    if declared is not None:
        fields["declared"] = declared
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


def _app(ctx, deployment: str):
    client_id = _arg(ctx, "client_id")
    if not client_id:
        lines = surfacesetup.app_registration()
        app = load_app(app_path(deployment)) if deployment else None
        if app:
            lines.append(f"configured: {APP_NAME}, client ID {app['client_id']}, owner {app['owner']}")
        return _emit(ctx, Found(lines=lines, status="INFO", fields={"app": APP_NAME}))
    if not deployment:
        return _fail(ctx, "name the deployment (--deployment DIR)")
    config = load_deployment(deployment)
    secret_file = Path(_arg(ctx, "client_secret_file") or Path(deployment) / SECRET_FILENAME).expanduser()
    owner = _arg(ctx, "owner") or config.get("principal_login", "")
    try:
        save_app(deployment, client_id, secret_file.read_text(encoding="utf-8").strip(), owner)
    except (OSError, ValueError) as exc:
        return _fail(ctx, str(exc))
    return _emit(ctx, Found(lines=[f"configured the {APP_NAME} App for owner {owner}"],
                            status="PASS", fields={"ok": True, "app": APP_NAME}))


def surface_cmd(ctx) -> tuple[str, dict]:
    action = _arg(ctx, "action") or "list"
    surface = _arg(ctx, "surface")
    deployment = _arg(ctx, "deployment")
    if action == "app":
        return _app(ctx, deployment)
    if not deployment:
        return _fail(ctx, "name the deployment (--deployment DIR)")
    if action not in ("enroll", "revoke", "list", "coverage"):
        return _fail(ctx, "action is enroll, revoke, list, coverage or app")
    config = load_deployment(deployment)
    try:
        registry = _registry(deployment, config)
        if action == "coverage":
            entries = registry.rows.coverage()
            lines = []
            for entry in entries:
                head = entry["display_name"] or entry["key"]
                lines.append(f"{entry['key']} ({head}, type"
                             f" {entry['type'] or 'unnamed'}, desk {entry['desk']}):")
                for element in entry["elements"]:
                    if element[0] == "routes":
                        for form, standing in element[1].items():
                            state = ("taken up" if standing[0] else
                                     "open" if standing[0] is not None else "underivable")
                            lines.append(f"  route {form}: {state} — {standing[1]}")
                    else:
                        state = "taken up" if element[1] else "open"
                        lines.append(f"  {element[0]}: {state} — {element[2]}")
            return _emit(ctx, Found(lines=lines or ["no surfaces configured"],
                                    status="INFO",
                                    fields={"surfaces": ", ".join(
                                        e["key"] for e in entries)}))
        if action == "enroll":
            if _arg(ctx, "verifier_hash") or _arg(ctx, "subject") or _arg(ctx, "audience") or _arg(ctx, "repos"):
                return _fail(ctx, "enroll takes no binding: a hash or claims offered to it enrol"
                                  " nothing by an operator's hand — enrolment completes at the"
                                  " surface's first verified presentation (GR #2406)")
            row = registry.enroll(
                surface, shape=_arg(ctx, "shape"), desk=_arg(ctx, "desk"),
                credential=_arg(ctx, "credential"), host=_arg(ctx, "host"),
                type_name=_arg(ctx, "type"), display_name=_arg(ctx, "display_name"),
                login=_arg(ctx, "login"),
                bundle=bool(_arg(ctx, "bundle_taken_up")), cadence=_arg(ctx, "cadence"))
            if _arg(ctx, "bundle_taken_up") or _arg(ctx, "cadence"):
                stated = []
                if row["uptake_bundle_at"]:
                    stated.append("bundle taken up")
                if row["uptake_cadence"]:
                    stated.append(f"cadence: {row['uptake_cadence']}")
                return _emit(ctx, Found(lines=[f"{surface}: uptake stated ({'; '.join(stated)})"],
                                        status="PASS", fields={"ok": True, "surface": surface,
                                                                "uptake": "; ".join(stated)}))
            if row["enrolled"]:
                return _emit(ctx, Found(lines=[f"confirmed {surface} ({row['credential']}, desk {registry.desk(surface)})"],
                                        status="PASS", fields={"ok": True, "surface": surface, "confirmed": True}))
            completes = (f"its host {row['host']}'s verified presentation"
                         if row.get("shape") == "persona" and row.get("host")
                         else "its first verified presentation")
            return _emit(ctx, Found(lines=[f"declared {surface} ({row['credential']}, desk {registry.desk(surface)}):"
                                           f" not enrolled — enrolment completes at {completes}"],
                                    status="PASS", fields={"ok": True, "surface": surface}))
        if action == "revoke":
            gone = registry.revoke(surface)
            return _emit(ctx, Found(lines=[f"revoked {surface}: {gone}"],
                                    status="PASS" if gone else "FAIL", fields={"revoked": gone}))
        rows = registry.rows.all()
    except (OSError, ValueError, ImportError, cred.CredentialProblem) as exc:
        return _fail(ctx, str(exc))
    lines = [f"{r['key']}: {r['shape']}, desk {r['desk']}, {r['credential']}, "
             f"{'enrolled' if r['enrolled'] else 'not enrolled'}"
             + (f", type {r['type']}" if r.get('type') else "")
             + (f", name {r['display_name']}"
                if r.get('display_name') and r['display_name'] != r['desk'] else "")
             + (f", host {r['host']}" if r.get('host') else "") for r in rows]
    return _emit(ctx, Found(lines=lines or ["no surfaces configured"], status="INFO",
                            fields={"surfaces": ", ".join(r["key"] for r in rows)}))
