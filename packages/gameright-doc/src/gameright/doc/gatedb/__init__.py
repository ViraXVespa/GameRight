"""The approval gates registry's routes (GR #2978): the crossing
that stands a coordination root's gates.md up in the coordination
tables, and the render leg that writes the file back from them —
the design database's two-leg form, carried to the registry the
SQL Design desk's Step 4 verdict modelled."""
from __future__ import annotations

from pathlib import Path

from . import load, render, schema, store


def _root(ctx) -> Path:
    root = getattr(ctx.args, "root", None)
    return Path(root) if root else Path.cwd()


def _connect(ctx):
    return store.connect()


def gates_cross(ctx) -> tuple[str, dict]:
    """The crossing: load the root's gates.md into the tables."""
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.GateDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-gates-db"}
    try:
        with conn.transaction():
            counts = load.cross_file(conn, root)
    except store.GateDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-gates-file"}
    finally:
        conn.close()
    ctx.out.line(
        f"The gates registry stands in the database ({schema.SCHEMA}): "
        f"{counts['gates']} gates, {counts['legs']} legs, "
        f"{counts['events']} events."
    )
    return "PASS", counts


def gates_render(ctx) -> tuple[str, dict]:
    """Render the root's gates.md from the tables, or check the drift."""
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.GateDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-gates-db"}
    try:
        with conn.transaction():
            schema.apply(conn)
            if getattr(ctx.args, "check", False):
                drift = render.check_render(conn, root)
                for line in drift:
                    ctx.out.line(line)
                if drift:
                    return "FAIL", {"drift": len(drift)}
                ctx.out.line("The standing gates.md and the registry's render agree, byte for byte.")
                return "PASS", {"drift": 0}
            text = render.render_text(conn)
            target = root / "gates.md"
            target.write_text(text, encoding="utf-8")
            ctx.out.line(f"Rendered {target} from the registry ({len(text)} bytes).")
            return "PASS", {"bytes": len(text)}
    finally:
        conn.close()
