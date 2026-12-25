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


def scenes(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        scenes_list(
            _root(ctx),
            path=getattr(ctx.args, "path", None),
            max_nodes=int(getattr(ctx.args, "max_nodes", 200) or 200),
        ),
    )
