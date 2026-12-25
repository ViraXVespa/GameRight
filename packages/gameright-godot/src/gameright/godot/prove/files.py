from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    stray_ok,
)


# The demo's Bot script floor (BOT.md, via bot_gate_lib.SHIP_BYTES): a
# live script at or over this many bytes fails the cap.
SCRIPT_CAP_BYTES = 10_000


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _gd_files(root: Path) -> list[Path]:
    # .coupling/ is the transient partner checkout (issue #1289),
    # not this tree. Its scripts stay out of cap, the dupe
    # scan and the stray scan. stray_ok acquits the stray rule
    # only, so it is not the exclusion.
    out = []
    for dirpath, filenames in _walk(root):
        rel = _rel(root, dirpath)
        if rel == ".coupling" or rel.startswith(".coupling/"):
            continue
        for name in filenames:
            if name.endswith(".gd"):
                out.append(dirpath / name)
    return sorted(out)
