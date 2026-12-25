from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _walk,
)
from .emit import _emit


def facade_cluster(root: Path, target: str) -> Found:
    """List a facade .gd and its stem-folder / stem_* helpers, by size."""
    if not root.is_dir():
        return _missing_root(root, "a facade")
    full = (root / target) if not Path(target).is_absolute() else Path(target)
    if full.is_dir():
        sibs = sorted(full.glob("*.gd"), key=lambda p: -p.stat().st_size)
        lines = [f"# facade cluster: folder {_rel(root, full)}", f"siblings={len(sibs)}"]
        lines.extend(f"{_rel(root, p)} bytes={p.stat().st_size}" for p in sibs)
        return Found(
            lines=lines,
            status="PASS" if sibs else "INFO",
            fields={"siblings": len(sibs), "total_bytes": sum(p.stat().st_size for p in sibs)},
        )
    if not full.is_file():
        return Found(
            lines=[
                f"No facade at {target} (under {root}).",
                "Give the repo-relative facade .gd path (example: scripts/app.gd) "
                "or a cluster folder.",
            ],
            fields={"siblings": 0},
        )
    full = full.resolve()
    # A helper inside <stem>/ resolves to the facade beside the folder.
    outer = full.parent.parent / (full.parent.name + ".gd")
    if full.stem != full.parent.name and (full.parent.parent / full.parent.name).is_dir() and outer.is_file():
        full = outer
    stem = full.stem
    found = [p for p in full.parent.glob("*.gd") if p.stem == stem or p.stem.startswith(stem + "_")]
    folder = full.parent / stem
    if folder.is_dir():
        found += list(folder.glob("*.gd"))
    if not found:
        found = [full]
    sibs = sorted(set(found), key=lambda p: -p.stat().st_size)
    total = sum(p.stat().st_size for p in sibs)
    lines = [
        f"# facade cluster: {_rel(root, full)} (stem {stem})",
        f"siblings={len(sibs)} total_bytes={total}",
    ]
    lines.extend(f"{_rel(root, p)} bytes={p.stat().st_size}" for p in sibs)
    return Found(
        lines=lines,
        status="PASS",
        fields={"siblings": len(sibs), "total_bytes": total},
    )


def facade(ctx) -> tuple[str, dict]:
    return _emit(ctx, facade_cluster(_root(ctx), str(getattr(ctx.args, "target", "") or "")))
