from __future__ import annotations
import re
from datetime import datetime
from pathlib import Path
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down
from .common import SKIP_PARTS


SCAN_ROOTS = ("scripts", "design", "scenes", "assets", "tools", ".grok", ".github")


SCAN_FILES = ("project.godot", "AGENTS.md", "README.md", "BOT.md", "GROK-BOT.md", "export_presets.cfg")


SCAN_SUFFIXES = {".gd", ".tscn", ".tres", ".gdshader", ".md", ".json", ".godot", ".cfg", ".txt", ".py", ".yml", ".yaml"}


MOVE_SKIP_PREFIXES = (*(d + "/" for d in SKIP_PARTS), "design/changelog/", "_logs/")  # root-relative


MOVE_SKIP_FILES = ("scripts/data/changelog.json",)  # the demo also skipped its own source file; gameright lives outside the tree


RELPATH = re.compile(r"""\b(?:preload|load|ResourceLoader\.load)\(\s*["'](?!res://|uid://|user://)([^"':%{}]+\.\w+)["']""")


_BARE_LB = r"(?<![A-Za-z0-9_/.\-])"


_BARE_LA = r"(?![A-Za-z0-9_])"


def _list_cluster(from_dir: Path, stem: str) -> list[Path]:
    """Facade `<from_dir>/<stem>.gd` + helpers in `<from_dir>/<stem>/*.gd`, plus legacy loose `<stem>_*.gd`."""
    files = []
    for p in sorted(from_dir.glob("*.gd")):
        if p.name == f"{stem}.gd" or p.name.startswith(f"{stem}_"):
            files.append(p)
    sub = from_dir / stem
    if sub.is_dir():
        files += sorted(sub.glob("*.gd"))
    return files


def _build_moves(files: list[Path], to_dir: Path, stem: str = "") -> list[tuple[Path, Path]]:
    """`stem` set (--stem mode): helpers that live in `<stem>/` keep that folder under to_dir."""
    moves = []
    for src in files:
        dst = to_dir / (stem if stem and src.parent.name == stem and src.stem != stem else "") / src.name
        moves.append((src, dst))
        uid = Path(str(src) + ".uid")
        if uid.exists():
            moves.append((uid, Path(str(dst) + ".uid")))
    return moves


def _rename_basenames(moves: list[tuple[Path, Path]]) -> list[tuple[str, str]]:
    """(old basename, new basename) for moves whose file name changed."""
    out = []
    for src, dst in moves:
        if src.suffix == ".gd" and src.name != dst.name:
            out.append((src.name, dst.name))
    return out


def _rewrite_text(text: str, pairs: list[tuple[str, str]], names: list[tuple[str, str]]) -> str:
    if pairs:
        table = dict(pairs)
        rx = re.compile("|".join(re.escape(o) for o, _ in sorted(pairs, key=lambda t: len(t[0]), reverse=True)))
        text = rx.sub(lambda m: table[m.group(0)], text)
    if names:
        table = dict(names)
        rx = re.compile(
            _BARE_LB + "(" + "|".join(re.escape(o) for o, _ in sorted(names, key=lambda t: len(t[0]), reverse=True)) + ")" + _BARE_LA
        )
        text = rx.sub(lambda m: table[m.group(1)], text)
    return text


def _rewrite_map(root: Path, moves: list[tuple[Path, Path]]) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for src, dst in moves:
        if src.suffix != ".gd":
            continue
        pairs.append(("res://" + _rel(root, src), "res://" + _rel(root, dst)))
        pairs.append((_rel(root, src), _rel(root, dst)))  # docs / code-map bare paths
    pairs.sort(key=lambda t: len(t[0]), reverse=True)
    return pairs


def _iter_text_files(root: Path) -> list[Path]:
    out: list[Path] = []
    seen: set[Path] = set()
    for name in SCAN_FILES:
        p = root / name
        if p.exists():
            out.append(p)
            seen.add(p.resolve())
    for root_name in SCAN_ROOTS:
        base = root / root_name
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in SCAN_SUFFIXES:
                continue
            s = str(p).replace("\\", "/")
            if _rel(root, p).startswith(MOVE_SKIP_PREFIXES) or _rel(root, p) in MOVE_SKIP_FILES or "/__pycache__/" in s:
                continue
            rp = p.resolve()
            if rp in seen:
                continue
            seen.add(rp)
            out.append(p)
    for p in [*root.glob("*.tscn"), *root.glob("*.md")]:
        rp = p.resolve()
        if rp not in seen:
            out.append(p)
            seen.add(rp)
    return out


def _virtual_view(
    root: Path,
    moves: list[tuple[Path, Path]],
    pairs: list[tuple[str, str]],
    names: list[tuple[str, str]],
    wrapper: bool,
) -> tuple[dict[Path, str], dict[Path, str]]:
    """The post-move tree, in memory: {post-move path: rewritten text} and originals.

    Every scanned file appears at its post-move path with its rewritten
    text, so the residual scan can run *before* anything moves — the
    demo scanned the real tree after moving and could only report.
    """
    move_map = {src.resolve(): dst.resolve() for src, dst in moves}
    view: dict[Path, str] = {}
    originals: dict[Path, str] = {}
    for path in _iter_text_files(root):
        try:
            text = path.read_bytes().decode("utf-8")
        except Exception:
            continue
        dest = move_map.get(path.resolve(), path.resolve())
        view[dest] = _rewrite_text(text, pairs, names)
        originals[dest] = text
    if wrapper:
        for src, dst in moves:
            if src.suffix == ".gd":
                view[src.resolve()] = f'extends "res://{_rel(root, dst)}"\n'
    return view, originals


def _find_residuals(
    root: Path,
    view: dict[Path, str],
    pairs: list[tuple[str, str]],
    moves: list[tuple[Path, Path]],
    wrapper_sources: set[Path],
) -> list[str]:
    """Old paths left anywhere (res:// or bare), and relative preload/load paths that no longer resolve."""
    residuals = []
    rx = [(o, re.compile(r"(?<![A-Za-z0-9_/.\-])" + re.escape(o) + r"(?![A-Za-z0-9_])")) for o, _ in pairs]
    moved_sources = {src.resolve() for src, _ in moves}
    for path in sorted(view, key=lambda p: _rel(root, p)):
        text = view[path]
        for old, r in rx:
            hit = old in text if old.startswith("res://") else bool(r.search(text.replace("res://" + old, "")))
            if hit:
                residuals.append(f"{_rel(root, path)} still has {old}")
        if path.suffix == ".gd":
            for m in RELPATH.finditer(text):
                target = (path.parent / m.group(1)).resolve()
                if target not in view and not (target.exists() and target not in moved_sources):
                    residuals.append(
                        f"{_rel(root, path)} relative {m.group(0)!s}) no longer resolves; use a res:// path"
                    )
    if wrapper_sources:
        keep = {_rel(root, s) for s in wrapper_sources}
        residuals = [
            r for r in residuals if not any(r.startswith(f"{k} still has ") for k in keep)
        ]
    return residuals


def _record_move_run(root: Path, report: list[str], status: str, note: str) -> str:
    """Write the run report in the tree's _logs layout (read by `gameright look summary move-cluster`)."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    job_dir = root / "_logs" / "move-cluster"
    job_dir.mkdir(parents=True, exist_ok=True)
    name = f"{stamp}-move-cluster.txt"
    body = "\n".join(report) + f"\nRESULT {status} {note}\n"
    (job_dir / name).write_text(body, encoding="utf-8")
    index = job_dir / "index.txt"
    old = index.read_text(encoding="utf-8") if index.is_file() else "# stamp\tstatus\tfile\tnote\n"
    row = f"{stamp}\t{status}\t{name}\t{note}\n"
    if old.startswith("#") and "\n" in old:  # newest first, under the header line
        head, _, rest = old.partition("\n")
        index.write_text(head + "\n" + row + rest, encoding="utf-8")
    else:
        index.write_text(row + old, encoding="utf-8")
    return f"_logs/move-cluster/{name}"
