"""Handler for `gameright shot curve`."""
from __future__ import annotations

from pathlib import Path

from . import db
from .config import ConfigError, load
from .render import render


def curve_cmd(ctx) -> tuple[str, dict]:
    root = Path(getattr(ctx.args, "root", None) or ".")
    try:
        cfg = load(getattr(ctx.args, "config", None) or None, root)
        path = db.db_path(cfg, getattr(ctx.args, "db", None) or None, root)
        runs = db.load_runs(path, cfg)
    except ConfigError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "curve-input"}
    for line in render(runs, cfg):
        ctx.out.line(line)
    return "PASS", {"runs": len(runs)}
