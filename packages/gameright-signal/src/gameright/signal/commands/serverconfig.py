from __future__ import annotations
from gameright.core.found import Found
from .common import _emit


def server_config_cmd(ctx) -> tuple[str, dict]:
    """The server-administration act (issue #2420,
    slice 5's standing cure): the deployment's declared
    server lines — its PostgreSQL settings and
    extensions — applied idempotently through the
    deployment's own admin credential, the service
    restart taken in the same act where a
    postmaster-context line changed and the declared
    restart route stands, and the standing state read
    back as the act's evidence. This is the step the
    deployment update fires on a code-changed cycle
    beside the schema adoption step, so a server line a
    window act declares stands carried by the
    deployment's own machinery thereafter; run by hand
    it is the rehearsal form. The admin credential
    comes from the deployment's credential store; it
    is never printed."""
    from .. import serverapply, serverconfig
    from ..setup import load_deployment

    deployment = getattr(ctx.args, "deployment", None)
    if not deployment:
        return _emit(ctx, Found(
            lines=["the server-administration leg is a "
                   "deployment's act: name its deployment "
                   "(--deployment) — the declared lines "
                   "and the admin credential both stand "
                   "in the deployment's directory"],
            status="FAIL", fields={"ok": False}))
    try:
        declared = serverconfig.load_declared(deployment)
        admin_dsn = serverconfig.read_admin_dsn(deployment)
    except serverconfig.ServerConfigRefusal as refused:
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL", fields={"ok": False}))
    try:
        import psycopg
        from psycopg import conninfo
    except ImportError:
        return _emit(ctx, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False}))
    config = load_deployment(deployment)
    database = ""
    for candidate in (str(config.get("domain", "")), admin_dsn):
        if candidate:
            database = conninfo.conninfo_to_dict(candidate).get(
                "dbname", "")
            if database:
                break

    def connect():
        return psycopg.connect(
            conninfo.make_conninfo(admin_dsn, dbname=database),
            autocommit=True)

    restart = None
    if declared.restart_argv:
        import subprocess

        def restart() -> None:
            completed = subprocess.run(
                list(declared.restart_argv),
                capture_output=True, text=True, timeout=300)
            if completed.returncode != 0:
                raise serverconfig.ServerConfigRefusal(
                    "the declared restart route failed "
                    f"(rc={completed.returncode}): "
                    f"{(completed.stderr or completed.stdout).strip()[:200]}"
                    " — the applied lines stand applied and "
                    "the restart stands owed")

    try:
        result = serverapply.apply_server_config(
            connect, declared, restart=restart)
    except serverconfig.ServerConfigRefusal as refused:
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL", fields={"ok": False}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the server-administration act failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    lines = []
    if result.changed:
        lines.append("applied: " + "; ".join(result.changed))
    else:
        lines.append("no change: every declared line already stands")
    if result.restart_taken:
        lines.append(
            f"the service restarted: postmaster start "
            f"{result.restart_taken}")
    for name, value in result.settings.items():
        lines.append(f"setting {name} stands {value!r} (running)")
    for name, version in result.extensions.items():
        lines.append(f"extension {name} {version} stands")
    for role, membership, held in result.grants:
        lines.append(
            f"{role} {'holds' if held else 'does not hold'} "
            f"{membership}")
    lines.append("the deployment's server lines stand as declared")
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"ok": True, "changed": result.changed,
                "restart_taken": result.restart_taken}))
