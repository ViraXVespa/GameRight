from __future__ import annotations
import time
from pathlib import Path
from gameright.core.found import Found
from ..githubadapter import AdapterConfig
from ..privacy import MARKS_FILENAME, derive_marks, write_marks
from ..publish import serve_domain
from ..setup import (
    SETUP_STEPS, guided_root, load_deployment, run_setup,
)
from .common import _emit, _split
from ..surfaceauth.registry import app_path


def setup_cmd(ctx) -> tuple[str, dict]:
    root = getattr(ctx.args, "root", None)
    guided = bool(getattr(ctx.args, "guided", False))
    if not root and not guided:
        return _emit(ctx, Found(lines=list(SETUP_STEPS), status="INFO", fields={"steps": len(SETUP_STEPS)}))
    if not root:
        # The guided form's stated default (GR #1556): the
        # deployment directory the guide names, in the
        # operator's own home.
        root = str(guided_root())
    found = run_setup(
        root,
        _split(getattr(ctx.args, "repos", "")),
        _split(getattr(ctx.args, "agents", "")),
        port=int(getattr(ctx.args, "port", 8790) or 8790),
        host=getattr(ctx.args, "host", None) or "127.0.0.1",
        display_tz=getattr(ctx.args, "tz", None) or "UTC",
        flag_receiver=getattr(ctx.args, "flag_receiver", None) or "flag-desk",
        domain_dsn=getattr(ctx.args, "domain_dsn", None) or "",
        guided=guided,
        domain_init=bool(getattr(ctx.args, "domain_init", False)),
    )
    return _emit(ctx, found)


def _privacy_marks_path(deployment: str, config: dict) -> str | None:
    """The deployment's privacy marks file (GR #1471): the
    path its config declares (``privacy_marks``, absolute or
    beside the deployment), else the standing filename
    beside the deployment — standing only when the file
    itself stands, so a deployment the census has not
    derived marks for serves uncensored, as it did before."""
    declared = config.get("privacy_marks")
    if declared:
        path = Path(declared)
        if not path.is_absolute():
            path = Path(deployment) / path
        return str(path) if path.exists() else None
    standing = Path(deployment) / MARKS_FILENAME
    return str(standing) if standing.exists() else None


def privacy_cmd(ctx) -> tuple[str, dict]:
    """The privacy marks derivation (GR #1471): read each
    named repo's own visibility from GitHub and write the
    marks file the serve layer censors by — the census
    rhythm's refresh act, never a hand-kept list. With
    --deployment, the repos are the deployment config's own
    and the file lands beside it under its standing name.
    Where the deployment declares the domain layer, the
    derivation also writes the layer's own marks record
    (GR #2580) in the same act — the record every composer
    composes the public document under — and a layer that
    cannot be written fails the act in plain words: the
    derivation never half-lands silently."""
    deployment = getattr(ctx.args, "deployment", None)
    out = getattr(ctx.args, "out", None)
    config: dict = {}
    if deployment:
        config = load_deployment(deployment)
        repos = [str(repo) for repo in config.get("repos", [])]
        out = out or str(Path(deployment) / MARKS_FILENAME)
    else:
        repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(
            lines=["name the repos to derive marks for "
                   "(--repos owner/repo,...) or a deployment "
                   "(--deployment DIR)"],
            status="FAIL", fields={"ok": False}))
    if not out:
        return _emit(ctx, Found(
            lines=["name the marks file to write (--out PATH), "
                   "or a deployment to write it beside"],
            status="FAIL", fields={"ok": False}))
    marks = derive_marks(repos)
    read_at = time.time()
    write_marks(out, marks, read_at=read_at)
    private = sorted(repo for repo, is_private in marks.items()
                     if is_private)
    lines = [f"{repo}: {'private' if is_private else 'public'}"
             for repo, is_private in sorted(marks.items())]
    lines.append(
        f"marks written to {out}: {len(private)} of "
        f"{len(marks)} repos private")
    fields = {"repos": len(marks), "private": len(private),
              "out": out}
    dsn = config.get("domain") if config.get("domain_init") \
        else None
    if dsn:
        from .. import domainread

        try:
            import psycopg
        except ImportError:
            lines.append(
                "the layer's marks record could not be written: "
                "psycopg is not installed — the postgres extra "
                "is the cure (gameright-signal[postgres])")
            fields["layer_marks"] = "unwritten"
            return _emit(ctx, Found(
                lines=lines, status="FAIL", fields=fields))
        try:
            db = psycopg.connect(dsn)
            try:
                domainread.store_layer_marks(
                    db, marks, read_at=read_at)
                db.commit()
            finally:
                db.close()
        except Exception as exc:
            lines.append(
                "the layer's marks record could not be written: "
                f"{type(exc).__name__}: {exc}")
            fields["layer_marks"] = "unwritten"
            return _emit(ctx, Found(
                lines=lines, status="FAIL", fields=fields))
        lines.append(
            f"the layer's marks record stands written: "
            f"{len(private)} of {len(marks)} repos private")
        fields["layer_marks"] = "written"
    return _emit(ctx, Found(
        lines=lines, status="PASS", fields=fields))


def serve_cmd(ctx) -> tuple[str, dict]:
    deployment = getattr(ctx.args, "deployment", None)
    if not deployment:
        # The bare form is retired with the journal
        # composition (GR #2024): the serve runs a
        # deployment's domain composition, and there is
        # no journal serve for a bare start to stand.
        return _emit(ctx, Found(
            lines=["name a deployment (--deployment DIR): the serve "
                   "runs a deployment's domain composition — the bare "
                   "journal form is retired (GR #2024), and GameRight's "
                   "serve supports domain deployments only"],
            status="FAIL",
            fields={"ok": False, "reason": "no deployment named"}))
    config = load_deployment(deployment)
    if not config.get("domain_init"):
        # A deployment without the domain declaration has
        # no serve (GR #2024): the journal composition it
        # would have run is retired, and the serve supports
        # domain deployments only. The refusal states the
        # ground and the road: declare the layer at setup.
        return _emit(ctx, Found(
            lines=["the deployment does not declare the domain layer "
                   "(domain_init): GameRight's serve supports domain "
                   "deployments only — the journal composition is "
                   "retired (GR #2024); declare the domain layer at "
                   "setup (signal setup --domain-init) and stand the "
                   "deployment up on it"],
            status="FAIL",
            fields={"ok": False,
                    "reason": "the deployment does not declare the domain layer"}))
    adapter_config = AdapterConfig(
        repos=tuple(config.get("repos", [])),
        principal_login=config.get("principal_login", ""),
        claim_boards=dict(config.get("claim_boards", {})),
    )
    # The domain serve (GR #1769; the separate composition
    # is GR #1813's cure, and the only composition since
    # GR #2024): the declaration stands this deployment on
    # the settled tables, in a process that opens no
    # journal — the domain layer's home is the deployment's
    # own Postgres database. Initialization is not a step
    # of this start (GR #1834): the schema and the corpus
    # are the setup act's — stood at the deployment's
    # stand-up or by the operator's populate command
    # since — and this start takes no step beyond the
    # state poll the serve answers from. The declaration
    # chooses the composition; it commissions no work here.
    # The serve sends the Grok Bot personas' signed webhook
    # wakes itself, from a listener thread in its own
    # process, using the deployment's registered webhooks.
    from ..grokbotdriver.wakedispatch import start_webhook_wakes

    start_webhook_wakes(config["domain"], deployment)
    serve_domain(config["domain"], str(app_path(deployment)),
                 config["webhook_secret"], config["host"],
                 int(config["port"]), adapter_config,
                 view_scope=tuple(config.get("view_scope") or ()) or None,
                 privacy_marks_path=_privacy_marks_path(deployment, config))
    return _emit(ctx, Found(lines=["server stopped"], status="INFO", fields={}))
