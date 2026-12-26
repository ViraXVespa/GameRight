"""Handler for `gameright prove release`."""
from __future__ import annotations

from pathlib import Path

from ..gates.runner import godot_bin
from .config import ReleaseError, load
from .run import prove_release


def release_cmd(ctx) -> tuple[str, dict]:
    root = Path(getattr(ctx.args, "root", None) or ".").resolve()
    if not root.is_dir():
        ctx.out.line(f"root not found: {root}. Nothing was run.")
        return "FAIL", {"error": "root-missing"}
    try:
        cfg = load(getattr(ctx.args, "config", None) or None, root)
    except ReleaseError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "release-config"}
    godot = godot_bin(getattr(ctx.args, "godot", None) or None)
    if godot is None:
        ctx.out.line("No Godot binary found (--godot, $GODOT_BIN, a godot on PATH, or the pinned install). Nothing was run.")
        return "FAIL", {"error": "godot-missing"}
    ok, lines = prove_release(root, Path(godot), cfg)
    for line in lines:
        ctx.out.line(line)
    return ("PASS" if ok else "FAIL"), {"preset": cfg["preset"] or "none"}
