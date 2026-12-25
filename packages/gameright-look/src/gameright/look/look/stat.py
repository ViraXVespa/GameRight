from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _git,
    _missing_root,
    _rel,
    _root,
    _routes_data,
    _walk,
    code_roots,
    git_stand_down,
    read_routes,
    routes_jobs,
)
from .emit import _emit


def _probe(path: Path) -> dict:
    row = {
        "bytes": 0, "lines": 0, "lf": 0, "crlf": 0,
        "tabs": 0, "space_indent": 0, "bom": 0, "exists": path.is_file(),
    }
    if not path.is_file():
        return row
    data = path.read_bytes()
    row["bytes"] = len(data)
    if data.startswith(b"\xef\xbb\xbf"):
        row["bom"] = 1
        data = data[3:]
    row["crlf"] = data.count(b"\r\n")
    row["lf"] = data.count(b"\n") - row["crlf"]
    row["tabs"] = data.count(b"\t")
    text_lines = data.decode("utf-8", errors="replace").splitlines()
    row["lines"] = len(text_lines)
    row["space_indent"] = sum(1 for line in text_lines if line.startswith(" ") and line.strip())
    return row


def stat_paths(
    root: Path, target: str, *, glob: str | None = None, max_files: int = 40
) -> Found:
    """Bytes, lines, BOM, EOL and indent for one path, a folder, or a glob."""
    if not root.is_dir():
        return _missing_root(root, "file stats")
    full = (root / target) if not Path(target).is_absolute() else Path(target)
    files: list[Path] = []
    if full.is_file():
        files = [full]
    elif full.is_dir():
        if glob:
            files = sorted(p for p in full.rglob(glob) if p.is_file())
        else:
            lines = [
                f"{target} is a folder. Pass --glob (example: --glob '*.gd') "
                "to stat the files inside it, or name one file."
            ]
            return Found(lines=lines, fields={"files": 0})
    else:
        return Found(
            lines=[
                f"No such path: {target} (under {root}).",
                "Stat names what exists; check the path, or use `gameright look xref` "
                "to find where a name lives.",
            ],
            status="FAIL",
            fields={"files": 0},
        )
    capped = files[: max(1, max_files)]
    lines = [
        "# stat: path\tbytes\tlines\tlf\tcrlf\ttabs\tspace_indent\tbom",
    ]
    total_bytes = 0
    for file_path in capped:
        row = _probe(file_path)
        total_bytes += int(row["bytes"])
        lines.append(
            f"{_rel(root, file_path)}\t{row['bytes']}\t{row['lines']}\t{row['lf']}\t"
            f"{row['crlf']}\t{row['tabs']}\t{row['space_indent']}\t{row['bom']}"
        )
    if len(files) > len(capped):
        lines.append(f"... {len(files) - len(capped)} more file(s) past --max {max_files}")
    return Found(
        lines=lines,
        status="PASS",
        fields={"files": len(capped), "bytes": total_bytes},
    )


def stat(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        stat_paths(
            _root(ctx),
            str(getattr(ctx.args, "target", "") or ""),
            glob=getattr(ctx.args, "glob", None),
            max_files=int(getattr(ctx.args, "max", 40) or 40),
        ),
    )
