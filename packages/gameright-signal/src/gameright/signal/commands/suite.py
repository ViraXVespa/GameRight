from __future__ import annotations

from gameright.core.found import Found

from .common import _emit
from .relay import _relay_connect


def _serve_url(ctx) -> str:
    """The serve the page reads from: the named
    --serve-url, or the running surface's own
    configuration — the suite judges the page at the
    surface the page's readers use."""
    url = str(getattr(ctx.args, "serve_url", "") or "")
    if url:
        return url
    from gameright.core import surfacecredential as cred

    _, config = cred.load(getattr(ctx.args, "surface", None))
    return str(config["serve_url"])


def suite_cmd(ctx) -> tuple[str, dict]:
    """The live suite (GR #3028): one continuous
    real-world scenario on the live db through the
    standing routes — every NOTIFY channel fired through
    its real sender and verified at its outcome,
    watchable on the page as it runs. `run` performs the
    scenario (or the --legs subset, the scoped form a
    failure narrows to); on a leg's failure the run files
    its own mechanically written repro and enrolls in
    its own notify for the issue's closure. `wait`
    stands on that enrollment's delivery for one issue.
    """
    from ..livesuite import run_suite, wait_for_issue

    action = str(getattr(ctx.args, "action", "run") or "run")
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    db.autocommit = True
    deployment = str(getattr(ctx.args, "deployment", "") or "")
    root = str(getattr(ctx.args, "root", "") or "")
    if action == "wait":
        number = int(getattr(ctx.args, "issue", 0) or 0)
        if not number:
            db.close()
            return _emit(ctx, Found(
                lines=["name the repro issue (--issue N)"],
                status="FAIL", fields={"ok": False}))
        bound = getattr(ctx.args, "timeout", None)
        ok, lines = wait_for_issue(
            db, number=number,
            bound=float(bound) if bound else None)
        db.close()
        return _emit(ctx, Found(
            lines=lines, status="PASS" if ok else "FAIL",
            fields={"ok": ok, "issue": number}))
    if action != "run":
        db.close()
        return _emit(ctx, Found(
            lines=[f"the suite's acts are run and wait (got"
                   f" {action!r})"],
            status="FAIL", fields={"ok": False}))
    write_db, refusal = _relay_connect(ctx)
    if refusal is not None:
        db.close()
        return _emit(ctx, refusal)
    assert write_db is not None

    def connect():
        fresh, refused = _relay_connect(ctx)
        assert fresh is not None
        return fresh

    legs = tuple(
        name.strip() for name in
        str(getattr(ctx.args, "legs", "") or "").split(",")
        if name.strip())
    try:
        clean, account = run_suite(
            db, write_db, connect,
            deployment=deployment, serve_url=_serve_url(ctx),
            root=root,
            worker=str(getattr(ctx.args, "worker", "") or ""),
            only=legs,
            pace=float(getattr(ctx.args, "pace", 3.0) or 0),
            bound=float(getattr(ctx.args, "bound", 300.0) or 300.0),
            fold_bound=float(
                getattr(ctx.args, "fold_bound", 240.0) or 240.0),
            wiring_bound=float(
                getattr(ctx.args, "wiring_bound", 420.0) or 420.0),
            file_repros=not bool(
                getattr(ctx.args, "no_file_repros", False)),
            out=lambda line: ctx.out.line(line),
        )
    finally:
        db.close()
        write_db.close()
    return _emit(ctx, Found(
        lines=[], status="PASS" if clean else "FAIL",
        fields={"ok": clean, "legs": len(account)}))
