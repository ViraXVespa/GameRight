"""lint pysplit --outline / --refs: the planning reads.

``outline`` prints one compact row per top-level unit — kind, key, line
range, exact bytes, the same-file names it uses — plus each method of a
class, so a split can be planned without reading the file body.
``refs`` lists every tracked file still naming a split file's old path.
"""
from __future__ import annotations

import ast
import subprocess
from pathlib import Path

from gameright.core.found import Found

from .pysplit_units import DEF, Module, loads

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist", "_logs"}
MAX_ROWS = 60


def depth_uses(node: ast.AST) -> list[str]:
    """Lines using __file__ or a .parents[...] lookup inside ``node``."""
    hits: set[int] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Name) and sub.id == "__file__":
            hits.add(sub.lineno)
        elif isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Attribute) \
                and sub.value.attr == "parents":
            hits.add(sub.lineno)
    return [f"L{n}" for n in sorted(hits)]


def outline(path: Path, cap: int, root: Path) -> Found:
    try:
        m = Module(path)
    except (OSError, SyntaxError, UnicodeDecodeError) as exc:
        return Found(lines=[f"lint pysplit: cannot read {path}: {exc}"], status="FAIL", fields={"error": "unreadable"})
    top = m.top_names()
    imported = {n for u in m.units if u.kind == "import" for n in u.names}
    known = set(top) | imported
    lines = [f"outline {_show(root, path)}: {len(m.src.encode('utf-8'))} B, {len(m.units)} top-level units, cap {cap} B"]
    lines.append(f"  {'kind':<7} {'key':<34} {'lines':<11} {'bytes':>6}  uses")
    big: list[str] = []
    depth: list[str] = []
    for u in m.units:
        used = sorted((loads([u.node]) & known) - set(u.names))
        size = m.size(u)
        flag = ""
        if size >= cap and u.kind in ("code", "main"):
            flag = "  OVER-CAP"
            big.append(u.key)
        d = depth_uses(u.node)
        if d:
            depth.append(f"{u.key} ({','.join(d)})")
            flag += "  __file__/parents"
        span = f"L{u.start}-{u.end}"
        lines.append(f"  {u.kind:<7} {u.key[:34]:<34} {span:<11} {size:>6}  {' '.join(used[:12])}{flag}")
        if isinstance(u.node, ast.ClassDef):
            for st in u.node.body:
                if isinstance(st, DEF):
                    s = m.lead(m.node_start(st), u.node.lineno)
                    msize = len(m.text(s, st.end_lineno).encode("utf-8"))
                    bases = ""
                    if isinstance(st, ast.ClassDef):
                        continue
                    lines.append(f"    .{"meth":<5} {('.' + st.name)[:34]:<34} {f'L{s}-{st.end_lineno}':<11} {msize:>6}  {bases}".rstrip())
    if depth:
        lines.append("depth-sensitive (__file__ / .parents[): " + "; ".join(depth)
                     + " — a source split moves the module one folder down; adjust the depth")
    if big:
        lines.append("single units at or over the cap (left whole, named): " + ", ".join(big))
    if m.tail.strip():
        lines.append(f"trailing lines after the last unit: {len(m.tail.strip().splitlines())} (they follow the last unit)")
    return Found(lines=lines, status="INFO", fields={"units": len(m.units), "bytes": len(m.src.encode("utf-8")),
                                                    "depth_uses": len(depth), "over_cap_units": len(big)})


def _show(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def tracked_files(root: Path) -> list[Path]:
    r = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True)
    if r.returncode == 0:
        return [root / p for p in r.stdout.decode("utf-8", "replace").split("\0") if p]
    out = []
    for p in root.rglob("*"):
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS):
            out.append(p)
    return out


def refs(old: str, root: Path) -> Found:
    """Every tracked text file still naming ``old`` (path, or its dotted module form)."""
    rel = old.replace("\\", "/").lstrip("./")
    needles = {rel}
    if rel.endswith(".py"):
        dotted = rel[:-3].replace("/", ".")
        parts = dotted.split(".")
        if "src" in parts:
            dotted = ".".join(parts[parts.index("src") + 1:])
        if dotted:
            needles.add(dotted)
    hits: list[str] = []
    files = 0
    for p in tracked_files(root):
        if _show(root, p) == rel:
            continue
        try:
            text = p.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if not any(n in text for n in needles):
            continue
        files += 1
        for i, line in enumerate(text.splitlines(), 1):
            if any(n in line for n in needles):
                hits.append(f"  {_show(root, p)}:{i}: {line.strip()[:110]}")
    lines = [f"refs {rel}: {len(hits)} line(s) in {files} file(s) still name it (searched: {', '.join(sorted(needles))})"]
    lines += hits[:MAX_ROWS]
    if len(hits) > MAX_ROWS:
        lines.append(f"  ... {len(hits) - MAX_ROWS} more")
    return Found(lines=lines, status="INFO", fields={"refs": len(hits), "files": files})
