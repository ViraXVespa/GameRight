"""ship pages-hash: a stable hash of the game-affecting export inputs.

Restored from the demo's `release.py pages-hash` (tools/lib/release/
pages_game_hash.py), so a Pages build can skip a full Godot export
when the hash has not moved. Generalised: the demo hashed a fixed
list of one game's tool paths; here the inputs are declared in
design/pages-hash.toml (`files`, `dirs`, `skip`, all tree-relative).
With no declaration the inputs are project.godot, export_presets.cfg
and every file under the tree's code roots. The hash covers each
file's tree-relative path and bytes, in path order, as the demo's
did. A tree with no project.godot, a declaration that cannot be
read, or no input files at all says so plainly and hashes nothing.
"""
from __future__ import annotations

import hashlib
import tomllib
from pathlib import Path

from gameright.core.found import Found, code_roots

CONFIG = "design/pages-hash.toml"
SKIP_PARTS = {".git", "_logs", "site", "docs", "_pages", ".godot"}
PROJECT_FILES = ("export_presets.cfg", "project.godot")


def _rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _declared(root: Path) -> tuple[list[str], list[str], set[str], str]:
    cfg = root / CONFIG
    if not cfg.is_file():
        roots, problem = code_roots(root)
        if problem:
            return [], [], set(), f"the code roots declaration cannot be read: {problem}"
        return list(PROJECT_FILES), roots, set(), ""
    try:
        data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [], [], set(), f"{CONFIG} cannot be read: {exc}"
    files = data.get("files", list(PROJECT_FILES))
    dirs = data.get("dirs", [])
    skip = data.get("skip", [])
    for key, val in (("files", files), ("dirs", dirs), ("skip", skip)):
        if not isinstance(val, list) or not all(isinstance(v, str) and v and not Path(v).is_absolute() and ".." not in Path(v).parts for v in val):
            return [], [], set(), f"{CONFIG}: {key} must be a list of tree-relative paths"
    return files, dirs, set(skip), ""


def input_files(root: Path) -> tuple[list[Path], str]:
    files, dirs, skip, problem = _declared(root)
    if problem:
        return [], problem
    out: list[Path] = [root / f for f in files if (root / f).is_file() and f not in skip]
    for folder in dirs:
        base = root / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or any(part in SKIP_PARTS for part in path.relative_to(root).parts):
                continue
            if _rel(root, path) in skip:
                continue
            out.append(path)
    return sorted(set(out), key=lambda p: _rel(root, p)), ""


def pages_hash(root: Path, out: str | None) -> Found:
    if not root.is_dir():
        return Found(lines=[f"ship pages-hash: {root} is not a directory. Nothing was hashed."], status="FAIL")
    if not (root / "project.godot").is_file():
        return Found(lines=[f"ship pages-hash: no project.godot in {root}; this is not a Godot project tree. Nothing was hashed."], status="FAIL")
    files, problem = input_files(root)
    if problem:
        return Found(lines=[f"ship pages-hash: {problem}. Nothing was hashed."], status="FAIL")
    if not files:
        return Found(lines=["ship pages-hash: none of the declared export inputs exist. Nothing was hashed."], status="FAIL")
    digest = hashlib.sha256()
    for path in files:
        digest.update(_rel(root, path).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    hexd = digest.hexdigest()
    lines = [f"game_hash={hexd} files={len(files)}"]
    if out:
        try:
            Path(out).write_text(hexd + "\n", encoding="utf-8")
        except OSError as exc:
            return Found(lines=[f"ship pages-hash: cannot write the stamp {out}: {exc}"], status="FAIL")
        lines.append(f"stamp written: {out}")
    return Found(lines=lines, status="PASS", fields={"game_hash": hexd, "files": len(files)})


def pages_hash_cmd(ctx) -> tuple[str, dict]:
    arg = getattr(ctx.args, "root", None)
    root = Path(str(arg)).expanduser().resolve() if arg else Path.cwd()
    found = pages_hash(root, getattr(ctx.args, "out", None) or None)
    ctx.out.extend(found.lines)
    return found.status, found.fields
