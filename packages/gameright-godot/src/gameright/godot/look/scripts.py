from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _walk,
)
from .emit import _emit


_GD_FUNC = re.compile(r"^(?:static\s+)?func\s+(\w+)\s*\(")


def gd_funcs(text: str) -> list[tuple[str, int, int, int]]:
    """[(name, start_line, end_line, utf8_bytes)] for column-0 GDScript funcs."""
    raw_lines = text.splitlines(keepends=True)
    starts = []
    for number, line in enumerate(raw_lines, 1):
        match = _GD_FUNC.match(line)
        if match:
            starts.append((match.group(1), number))
    out = []
    for index, (name, start) in enumerate(starts):
        end = starts[index + 1][1] - 1 if index + 1 < len(starts) else len(raw_lines)
        size = len("".join(raw_lines[start - 1 : end]).encode("utf-8"))
        out.append((name, start, end, size))
    return out


def scripts_inventory(
    root: Path,
    *,
    path: str | None = None,
    top_funcs: int = 6,
    names_only: bool = False,
    all_names: bool = False,
) -> Found:
    """Function inventory per .gd file, largest funcs first."""
    if not root.is_dir():
        return _missing_root(root, "script inventory")
    files: list[Path] = []
    if path:
        target = root / path
        if target.is_file() and target.suffix == ".gd":
            files = [target]
        elif target.is_dir():
            files = sorted(p for p in target.rglob("*.gd") if p.is_file())
        else:
            return Found(
                lines=[
                    f"No .gd file or folder at {path} (under {root}).",
                    "Give a repo-relative .gd path or a folder of them, or omit --path "
                    "for the live scripts/ and tools/data/ trees.",
                ],
                fields={"files": 0},
            )
    else:
        for sub in ("scripts", "tools/data"):
            base = root / sub
            if base.is_dir():
                files.extend(p for p in base.rglob("*.gd") if p.is_file())
        if not files:
            for dirpath, names in _walk(root):
                files.extend(dirpath / n for n in names if n.endswith(".gd"))
        files = sorted(set(files))

    lines = [f"# scripts: {len(files)} .gd file(s) under {root}"]
    total_funcs = 0
    for file_path in files:
        try:
            text = file_path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        funcs = gd_funcs(text)
        total_funcs += len(funcs)
        rel = _rel(root, file_path)
        if names_only or all_names:
            if all_names:
                shown = [name for name, _s, _e, _b in funcs]
            else:
                ranked = sorted(funcs, key=lambda item: -item[3])
                shown = [name for name, _s, _e, _b in ranked[: max(0, top_funcs)]]
            lines.append(f"{rel} funcs={len(funcs)}")
            lines.append("  " + (", ".join(shown) if shown else "(none)"))
        else:
            lines.append(f"{rel} bytes={file_path.stat().st_size} funcs={len(funcs)}")
            ranked = sorted(funcs, key=lambda item: -item[3])
            for name, start, end, size in ranked[: max(0, top_funcs)]:
                lines.append(f"  {name} L{start}-{end} bytes={size}")
    return Found(
        lines=lines,
        status="PASS" if files else "INFO",
        fields={"files": len(files), "funcs": total_funcs},
    )


def scripts(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        scripts_inventory(
            _root(ctx),
            path=getattr(ctx.args, "path", None),
            top_funcs=int(getattr(ctx.args, "top_funcs", 6) or 6),
            names_only=bool(getattr(ctx.args, "names", False)),
            all_names=bool(getattr(ctx.args, "all_names", False)),
        ),
    )
