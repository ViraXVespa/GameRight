"""``gameright look`` find commands, Godot half.

The look group's generic half (xref, func, route, stat, changed) and
``look context`` were extracted to the ``gameright-look`` package in
reorganization step 4 (``gameright.look``); this module is the Godot
third of the original module — the .tscn/.gd-shaped lookups — moved
from the root distribution's ``wdbtools`` into the Godot toolset in
step 5, beside gates and lint:

    scenes   .tscn nodes and attached scripts, headers only
    facade   a facade script and its cluster-folder helpers, by size
    scripts  function inventory per .gd file, largest first

The shared lookup helpers live in ``gameright.core.found``
(step 4.0); this module and gameright-look share nothing else — the
tiny ``_emit`` adapter is duplicated in both on purpose, so neither
half imports the other. (The generic half's ``look func`` never
depended on this module's ``gd_funcs`` parser: it carries its own
declaration span logic, so the parser moves with this module whole
and there is no cross-half seam to re-point.)

The builders are pure (tree in, lines out) so they are testable without
the CLI; the handlers at the bottom are thin registry adapters.
"""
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


# --------------------------------------------------------------------------
# scripts — GDScript function inventory
# --------------------------------------------------------------------------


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


# --------------------------------------------------------------------------
# scenes — .tscn headers
# --------------------------------------------------------------------------

_TSCN_EXT = re.compile(r'^\[ext_resource[^\]]*\bpath="([^"]+)"[^\]]*\bid="([^"]+)"')
_TSCN_NODE = re.compile(r'^\[node\s+name="([^"]+)"(?:\s+type="([^"]*)")?(?:\s+parent="([^"]*)")?')
_TSCN_SCRIPT = re.compile(r'^script\s*=\s*ExtResource\("([^"]+)"\)')


def scenes_list(root: Path, *, path: str | None = None, max_nodes: int = 200) -> Found:
    """List .tscn nodes and attached scripts without dumping scene bodies."""
    if not root.is_dir():
        return _missing_root(root, "scenes")
    base = root / (path or "scenes")
    scenes: list[Path] = []
    if base.is_file() and base.suffix == ".tscn":
        scenes = [base]
    elif base.is_dir():
        scenes = sorted(p for p in base.rglob("*.tscn") if p.is_file())
    if not scenes:
        return Found(
            lines=[
                f"No .tscn files under {path or 'scenes'} (under {root}).",
                "Give --path a scene file or a folder of scenes.",
            ],
            fields={"scenes": 0, "nodes": 0},
        )
    lines = [f"# scenes: {len(scenes)} file(s), node cap {max_nodes}"]
    total_nodes = 0
    total_scripts = 0
    truncated = False
    for scene in scenes:
        if total_nodes >= max_nodes:
            truncated = True
            break
        lines.append(f"SCENE {_rel(root, scene)} bytes={scene.stat().st_size}")
        resources: dict[str, str] = {}
        for raw in scene.read_text(encoding="utf-8", errors="replace").splitlines():
            match = _TSCN_EXT.match(raw)
            if match:
                resources[match.group(2)] = match.group(1)
                continue
            match = _TSCN_NODE.match(raw)
            if match:
                if total_nodes >= max_nodes:
                    truncated = True
                    break
                total_nodes += 1
                lines.append(
                    f"NODE {match.group(1)} type={match.group(2) or '?'} "
                    f"parent={match.group(3) or '.'}"
                )
                continue
            match = _TSCN_SCRIPT.match(raw)
            if match:
                total_scripts += 1
                lines.append(f"SCRIPT {resources.get(match.group(1), match.group(1))}")
        lines.append("")
    if truncated:
        lines.append(f"node cap reached ({max_nodes}); raise --max-nodes for more")
    return Found(
        lines=lines,
        status="PASS",
        fields={"scenes": len(scenes), "nodes": total_nodes, "scripts": total_scripts},
    )


# --------------------------------------------------------------------------
# facade — a facade script and its cluster helpers
# --------------------------------------------------------------------------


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


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def scenes(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        scenes_list(
            _root(ctx),
            path=getattr(ctx.args, "path", None),
            max_nodes=int(getattr(ctx.args, "max_nodes", 200) or 200),
        ),
    )


def facade(ctx) -> tuple[str, dict]:
    return _emit(ctx, facade_cluster(_root(ctx), str(getattr(ctx.args, "target", "") or "")))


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
