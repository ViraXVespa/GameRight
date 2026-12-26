"""lint pysplit: outline, split and stale-reference reads for Python files.

``--outline FILE`` lists a module's top-level units with sizes and uses;
``--plan PLAN`` slices a source file into a package behind its facade
(or a test file flat into numbered files plus a kit) by line range;
``--refs OLD`` lists tracked files still naming a split file's old path.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import Found

from .pysplit_outline import outline, refs
from .pysplit_run import run_plan


def _root(ctx, anchor: Path) -> Path:
    given = getattr(ctx.args, "root", None)
    if given:
        return Path(given).resolve()
    import subprocess
    r = subprocess.run(["git", "-C", str(anchor if anchor.is_dir() else anchor.parent), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else Path.cwd()


def pysplit(ctx) -> tuple[str, dict]:
    a = ctx.args
    modes = [("outline", getattr(a, "outline", None)), ("plan", getattr(a, "plan", None)), ("refs", getattr(a, "refs", None))]
    chosen = [(k, v) for k, v in modes if v]
    if len(chosen) != 1:
        found = Found(lines=["lint pysplit: name exactly one of --outline FILE, --plan PLAN, --refs OLD_PATH"],
                      status="FAIL", fields={"error": "mode"})
    else:
        mode, value = chosen[0]
        cap = int(getattr(a, "cap", None) or 10000)
        if mode == "refs":
            root = _root(ctx, Path.cwd())
            found = refs(str(value), root)
        else:
            p = Path(value)
            p = p if p.is_absolute() else Path.cwd() / p
            root = _root(ctx, p)
            if mode == "outline":
                found = outline(p, cap, root)
            else:
                found = run_plan(p, root, cap, bool(getattr(a, "dry_run", False)), bool(getattr(a, "force", False)))
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
