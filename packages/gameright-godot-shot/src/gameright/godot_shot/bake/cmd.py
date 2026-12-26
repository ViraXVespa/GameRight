"""Handler for `gameright shot bake`."""
from __future__ import annotations

from pathlib import Path

from .config import BakeError, load
from .runner import run_step, select


def bake_cmd(ctx) -> tuple[str, dict]:
    root = Path(getattr(ctx.args, "root", None) or ".").resolve()
    if not root.is_dir():
        ctx.out.line(f"root not found: {root}. Nothing was run.")
        return "FAIL", {"error": "root-missing"}
    try:
        steps = load(getattr(ctx.args, "config", None) or None, root)
    except BakeError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "bake-config"}
    if getattr(ctx.args, "list", False):
        for s in steps:
            ctx.out.line(f"{s['name']}\t{s.get('group') or '-'}\t{' '.join(s['argv'])}\toutputs: {', '.join(s['outputs'])}")
        return "INFO", {"steps": len(steps)}
    picked, why = select(steps, getattr(ctx.args, "step", None) or None,
                         getattr(ctx.args, "step_group", None) or None, bool(getattr(ctx.args, "all", False)))
    if why:
        ctx.out.line(why)
        return "FAIL", {"error": "bake-selection"}
    failed = 0
    for step in picked:
        ok, lines = run_step(root, step)
        failed += 0 if ok else 1
        for line in lines:
            ctx.out.line(line)
        if not ok:
            break
    return ("FAIL" if failed else "PASS"), {"ran": len(picked), "failed": failed}
