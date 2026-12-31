"""The deployment state's routes (GR #2983; rebuild Step 5): the
crossing that stands a deployment tree's classified state
population up in the deployment tables, and the verification leg
that proves deep-equality of parsed content, file vs rows, per
class — design §12.2's acceptance, in the two-leg form the design
database and the gates registry established.
"""
from __future__ import annotations

from pathlib import Path

from . import load, store


def _root(ctx) -> Path:
    root = getattr(ctx.args, "root", None)
    return Path(root) if root else Path.cwd()


def deployment_cross(ctx) -> tuple[str, dict]:
    """The crossing: load the tree's classified population whole."""
    root = _root(ctx)
    try:
        conn = store.connect()
    except store.DeployDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-deployment-db"}
    try:
        with conn.transaction():
            counts = load.cross_tree(conn, root)
    except store.DeployDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "incomplete-population"}
    finally:
        conn.close()
    crossed = ", ".join(f"{name}={count}" for name, count in counts.items())
    ctx.out.line(f"The deployment state stands in the database: {crossed}.")
    return "PASS", counts


def deployment_verify(ctx) -> tuple[str, dict]:
    """The proof: deep-equality of parsed content, file vs rows."""
    root = _root(ctx)
    try:
        conn = store.connect()
    except store.DeployDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-deployment-db"}
    try:
        failures = load.verify_tree(conn, root)
    except store.DeployDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "incomplete-population"}
    finally:
        conn.close()
    if failures:
        for failure in failures:
            ctx.out.line(failure)
        return "FAIL", {"failures": len(failures)}
    ctx.out.line(
        "Every crossed class reads back deep-equal to its file: "
        "state documents, watch states, the monitor cursor's maps, "
        "the reconciler's maps, and every record population."
    )
    return "PASS", {"failures": 0}
