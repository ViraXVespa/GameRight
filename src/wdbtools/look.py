"""``gameright look`` find commands: the demo's find.py, rebuilt on the registry.

The tools audit assigns find.py to the look group nearly whole — it is
"the read-only lookup set every Godot project wants" — so this module
rebuilds all eight of its lookups as registry commands:

    xref     text search (index first; --expand lists one file's hits)
    func     one GDScript or Python declaration, nothing around it
    route    one routes.yaml door or job card (or the door list)
    scenes   .tscn nodes and attached scripts, headers only
    facade   a facade script and its cluster-folder helpers, by size
    stat     bytes / lines / BOM / EOL / indent for a path, no body dump
    scripts  function inventory per .gd file, largest first
    changed  git-changed paths with sizes, or per-path change history

Rebuilt, not copied: the demo's modules lean on its boot/agent_log/gd_lib
stack and on PyYAML-shaped route loading; here everything is stdlib-only
(routes.yaml is read by the small subset parser below), every command
takes ``--root`` the way ``look context`` does, and every missing or
unknown target degrades to a plain-words INFO result with exit 0 instead
of the demo's hard failures. One demo mode is deliberately dropped:
``changed --prior-week`` belongs to the game repos' Grok Build week
system, which this repo does not inherit (CONVENTIONS.md).

The builders are pure (tree in, lines out) so they are testable without
the CLI; the handlers at the bottom are thin registry adapters.
"""
from __future__ import annotations

import fnmatch
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

# Directories no lookup ever descends into: VCS internals, generated or
# cached output, and run logs. The demo skipped its archives the same way.
PRUNE_DIRS = {
    ".git",
    ".godot",
    "__pycache__",
    "_cache",
    "_logs",
    "_out",
    ".archive_worktrees",
    "archives",
    "node_modules",
}

MAX_LINE_CHARS = 200

# xref: at or below this many hits they print directly; above it the
# answer is a per-file index and --expand drills into one file.
XREF_FLAT_HITS = 30
XREF_MAX_FILES = 20
XREF_COLLECT_FILES = 600
XREF_SCAN_HITS = 3000
XREF_DEFAULT_PATHS = ("scripts", "scenes", "tools", "design", "data")

FUNC_PREVIEW_LINES = 20


@dataclass
class Found:
    """One lookup's printable lines plus its result fields."""

    lines: list[str] = field(default_factory=list)
    status: str = "INFO"
    fields: dict = field(default_factory=dict)


def _clip(text: str, limit: int = MAX_LINE_CHARS) -> str:
    text = text.rstrip()
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def _root(ctx) -> Path:
    arg = getattr(ctx.args, "root", None)
    if arg:
        return Path(str(arg)).expanduser()
    return Path(__file__).resolve().parents[2]


def _rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _walk(root: Path):
    """(dirpath, filenames) under root, pruned and deterministically sorted."""
    import os

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in PRUNE_DIRS)
        yield Path(dirpath), sorted(filenames)


def _missing_root(root: Path, what: str) -> Found:
    return Found(
        lines=[
            f"Root not found: {root} is not a directory.",
            f"Nothing was searched for {what}. Pass --root with the tree to look in.",
        ],
        status="INFO",
        fields={"root": str(root), "found": 0},
    )


# --------------------------------------------------------------------------
# xref — text search
# --------------------------------------------------------------------------


def xref_search(
    root: Path,
    pattern: str,
    *,
    search_path: str | None = None,
    include: str = "*",
    regex: bool = False,
    expand: str | None = None,
) -> Found:
    """Search text under root. Index-first output, like the demo's xref."""
    if not root.is_dir():
        return _missing_root(root, f'"{pattern}"')
    try:
        rx = re.compile(pattern if regex else re.escape(pattern), re.IGNORECASE)
    except re.error as exc:
        return Found(
            lines=[f'"{pattern}" is not a usable regular expression: {exc}'],
            fields={"pattern": pattern, "hits": 0},
        )
    bases: list[Path] = []
    if search_path:
        bases = [root / search_path]
    else:
        bases = [root / name for name in XREF_DEFAULT_PATHS if (root / name).exists()]
        for name in ("project.godot", "export_presets.cfg"):
            if (root / name).is_file():
                bases.append(root / name)
        if not bases:
            bases = [root]

    # hits per file: (relative path, [(line number, clipped line), ...])
    # The caps bound what is *collected* (files with hits, total hits),
    # never what is scanned: stopping the scan early would silently miss
    # matches in files the walk had not reached yet.
    per_file: dict[str, list[tuple[int, str]]] = {}
    scanned = 0
    total_hits = 0
    truncated = False
    for base in bases:
        if not base.exists():
            continue
        candidates = [base] if base.is_file() else [
            dirpath / name
            for dirpath, names in _walk(base if base.is_dir() else base.parent)
            for name in names
        ]
        for path in candidates:
            if total_hits >= XREF_SCAN_HITS or len(per_file) >= XREF_COLLECT_FILES:
                truncated = True
                break
            if not fnmatch.fnmatch(path.name, include):
                continue
            try:
                data = path.read_bytes()
            except OSError:
                continue
            if b"\0" in data[:2048]:
                continue  # binary; a text search has nothing to say about it
            scanned += 1
            rel = _rel(root, path)
            for number, line in enumerate(
                data.decode("utf-8", errors="replace").splitlines(), 1
            ):
                if rx.search(line):
                    per_file.setdefault(rel, []).append((number, _clip(line.strip())))
                    total_hits += 1
        if truncated:
            break

    header = [
        f"# xref: {pattern}",
        f"root: {root}",
        f"searched: {scanned} file(s), {total_hits} hit(s) in {len(per_file)} file(s)"
        + (" (scan stopped at the cap)" if truncated else ""),
    ]
    if total_hits == 0:
        return Found(
            lines=header
            + [
                f'No matches for "{pattern}".',
                "Searched: "
                + ", ".join(_rel(root, b) for b in bases if b.exists())
                + f" (names matching {include}).",
                "Try a shorter or differently-cased fragment, or --regex for a pattern.",
            ],
            fields={"pattern": pattern, "hits": 0, "files": 0},
        )

    lines = list(header)
    if expand:
        wanted = [
            rel
            for rel in per_file
            if rel == expand or rel.endswith("/" + expand) or rel.endswith(expand)
        ]
        if not wanted:
            lines.append(f'No hits in a file matching "{expand}" to expand.')
            lines.append("Files with hits: " + ", ".join(sorted(per_file)[:XREF_MAX_FILES]))
        for rel in sorted(wanted):
            lines.append(f"## {rel}")
            for number, text in per_file[rel]:
                lines.append(f"  {rel}:{number}: {text}")
        return Found(
            lines=lines,
            status="PASS",
            fields={"pattern": pattern, "hits": total_hits, "files": len(per_file)},
        )

    if total_hits <= XREF_FLAT_HITS:
        for rel in sorted(per_file):
            for number, text in per_file[rel]:
                lines.append(f"  {rel}:{number}: {text}")
    else:
        ranked = sorted(per_file.items(), key=lambda item: (-len(item[1]), item[0]))
        lines.append("Index (most hits first; --expand FILE lists one file's hits):")
        for rel, hits in ranked[:XREF_MAX_FILES]:
            number, text = hits[0]
            lines.append(f"  {rel} hits={len(hits)} first={number}: {text}")
        if len(ranked) > XREF_MAX_FILES:
            lines.append(f"  ... and {len(ranked) - XREF_MAX_FILES} more file(s) with hits")
    return Found(
        lines=lines,
        status="PASS",
        fields={"pattern": pattern, "hits": total_hits, "files": len(per_file)},
    )


# --------------------------------------------------------------------------
# func / scripts — GDScript and Python declarations
# --------------------------------------------------------------------------

_GD_DECL = re.compile(
    r"^(?P<indent>\t*)(?:static\s+)?(?:func|const|var|signal|enum|class_name)\s+"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
)
_GD_FUNC = re.compile(r"^(?:static\s+)?func\s+(\w+)\s*\(")
_PY_DEF = re.compile(r"^(?P<indent>[ \t]*)(?:async\s+)?(?:def|class)\s+(?P<name>\w+)\s*[(:]")


def _trim_tail(lines: list[str], start: int, end: int, indent: str) -> int:
    """Drop trailing blanks and comments at or left of the declaration's indent."""
    while end > start + 1:
        line = lines[end - 1]
        if not line.strip():
            end -= 1
            continue
        stripped = line.lstrip("\t ")
        if stripped.startswith("#") and len(line) - len(stripped) <= len(indent):
            end -= 1
            continue
        break
    return end


def decl_span(lines: list[str], name: str, python: bool) -> tuple[int, int] | None:
    """[start, end) of the first declaration of ``name``, or None.

    A declaration runs until the next declaration at the same indent; a
    column-0 GDScript func also ends at column-0 code (an @export line,
    a signal, module-level statements in Python).
    """
    pattern = _PY_DEF if python else _GD_DECL
    for i, line in enumerate(lines):
        match = pattern.match(line)
        if not match or match.group("name") != name:
            continue
        indent = match.group("indent")
        end = len(lines)
        quote = ""
        for j in range(i + 1, len(lines)):
            other = lines[j]
            if quote:
                if quote in other:
                    quote = ""
                continue  # inside a Python docstring: not code, not a decl
            for mark in ('"""', "'''"):
                if other.count(mark) % 2:
                    quote = mark if not quote else ""
                    break
            if quote:
                continue
            nxt = pattern.match(other)
            if nxt and nxt.group("indent") == indent:
                end = j
                break
            if (
                not indent
                and other.strip()
                and not other[0].isspace()
                and not other.startswith("#")
            ):
                # Column-0 code (or a decorator of the next declaration)
                # ends a column-0 func/def; it is never this one's body.
                end = j
                break
        return i, _trim_tail(lines, i, end, indent)
    return None


def _decl_files(root: Path) -> list[Path]:
    files = []
    for dirpath, names in _walk(root):
        for name in names:
            if name.endswith((".gd", ".py")):
                files.append(dirpath / name)
    return files


def func_lookup(root: Path, name: str, *, path: str | None = None, full: bool = False) -> Found:
    """Show one declaration: the named file's, or the unique one in the tree."""
    if not root.is_dir():
        return _missing_root(root, f'"{name}"')
    candidates: list[Path] = []
    if path:
        target = root / path
        if not target.is_file():
            return Found(
                lines=[
                    f"No such file: {path} (under {root}).",
                    "Give a repo-relative .gd or .py path, or omit --path to search the tree.",
                ],
                fields={"name": name, "found": 0},
            )
        candidates = [target]
    else:
        candidates = _decl_files(root)

    found_in: list[tuple[Path, int, int, list[str]]] = []
    for candidate in candidates:
        try:
            lines = candidate.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        span = decl_span(lines, name, candidate.suffix == ".py")
        if span is not None:
            found_in.append((candidate, span[0], span[1], lines))
            if path:
                break

    if not found_in:
        return Found(
            lines=[
                f'No declaration named "{name}" found'
                + (f" in {path}." if path else f" under {root}."),
                "Names are matched exactly, as func/const/var/signal/enum/class_name "
                "in .gd files and def/class in .py files.",
                "Try `gameright look scripts` for the function inventory, or check the spelling.",
            ],
            fields={"name": name, "found": 0},
        )
    if len(found_in) > 1:
        lines = [f'"{name}" is declared in {len(found_in)} files; pick one with --path:']
        for candidate, start, _end, _lines in found_in[:XREF_MAX_FILES]:
            lines.append(f"  {_rel(root, candidate)} L{start + 1}")
        return Found(lines=lines, fields={"name": name, "found": len(found_in)})

    candidate, start, end, all_lines = found_in[0]
    body = all_lines[start:end]
    shown = body if full else body[:FUNC_PREVIEW_LINES]
    lines = [
        f"# {name} — {_rel(root, candidate)} L{start + 1}-{end} ({end - start} line(s))",
    ]
    lines.extend(shown)
    if len(shown) < len(body):
        lines.append(f"... {len(body) - len(shown)} more line(s); --full prints the whole declaration")
    return Found(
        lines=lines,
        status="PASS",
        fields={"name": name, "found": 1, "path": _rel(root, candidate)},
    )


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
# route — routes.yaml door / job cards
# --------------------------------------------------------------------------


def _yaml_scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def parse_routes(text: str) -> dict:
    """Parse the routes.yaml subset the cards need: nested string maps.

    routes.yaml is written in a regular block style (two-space indents,
    scalar values, ``{}`` / ``[]`` for empties, no anchors), so a small
    indentation parser covers it without a YAML dependency. Inline maps
    like ``{a: 1}`` are kept as their literal text — the cards never
    need their insides.
    """
    root_node: dict = {}
    stack: list[tuple[int, dict]] = [(-1, root_node)]
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if stripped.startswith("- "):
            continue  # block lists: not part of any card
        key, sep, value = stripped.partition(":")
        if not sep:
            continue
        key = _yaml_scalar(key)
        value = value.strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if value in ("", "|", ">"):
            child: dict = {}
            parent[key] = child
            stack.append((indent, child))
        elif value == "{}":
            parent[key] = {}
        else:
            parent[key] = _yaml_scalar(value)
    return root_node


def _doc_digest(root: Path, rel_path: str, headings: bool) -> list[str]:
    """One doc's Status / Read when lines, and (optionally) its headings."""
    target = root / rel_path
    if not target.is_file():
        return [f"{rel_path}\t(missing)"]
    out = [rel_path]
    sections = 0
    read_when = ""
    in_fence = False
    for number, line in enumerate(
        target.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1
    ):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("##"):
            sections += 1
        if headings and (line.startswith("#") or line.startswith(("Status:", "Read when:"))):
            out.append(f"  L{number}\t{_clip(line.strip(), 110)}")
        elif not headings and line.startswith("Read when:"):
            read_when = _clip(line.strip(), 110)
    if not headings:
        out = [f"{rel_path}\t{read_when or 'Read when: (none)'}\t{sections} sections"]
    return out


def route_card(
    root: Path,
    *,
    door: str | None = None,
    job: str | None = None,
    digest: bool = False,
    gates: bool = False,
) -> Found:
    """Print one door or job card from design/routes.yaml."""
    routes_path = root / "design" / "routes.yaml"
    if not root.is_dir():
        return _missing_root(root, "a route card")
    if not routes_path.is_file():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Route cards need a tree that carries design/routes.yaml "
                "(the game repos do; this tools repo does not).",
            ],
            fields={"found": 0},
        )
    data = parse_routes(routes_path.read_text(encoding="utf-8-sig", errors="replace"))
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    smokes = data.get("smokes") if isinstance(data.get("smokes"), dict) else {}
    flows = data.get("shot_flows") if isinstance(data.get("shot_flows"), dict) else {}

    def gate_lines() -> list[str]:
        gate_map = data.get("gates") if isinstance(data.get("gates"), dict) else {}
        parts = []
        for name, spec in gate_map.items():
            if isinstance(spec, dict):
                stem = str(spec.get("file") or "").removeprefix("design/").removesuffix(".md")
                parts.append(f"{stem}={spec.get('when') or ''}" if gates else stem)
        if not parts:
            return []
        if gates:
            return ["gates\tdesign/<name>.md, open only when its when matches: " + " ".join(parts)]
        return [
            f"gates\t{len(parts)} gate docs, open one only when its trigger applies; "
            "--gates lists names and triggers"
        ]

    if job:
        door_name, _, job_name = job.partition(".")
        spec = doors.get(door_name) if isinstance(doors.get(door_name), dict) else None
        jobs = spec.get("jobs") if isinstance(spec, dict) and isinstance(spec.get("jobs"), dict) else {}
        if not job_name or job_name not in jobs:
            known = sorted(
                f"{d}.{j}" for d, s in doors.items() if isinstance(s, dict)
                for j in (s.get("jobs") or {})
            )
            return Found(
                lines=[
                    f'No job "{job}" in routes.yaml.',
                    "Jobs are named door.job. Known jobs: " + (", ".join(known) or "none"),
                    "A job with no card is a new or undocumented area: plan it, do not guess.",
                ],
                fields={"found": 0},
            )
        if digest:
            return Found(
                lines=_doc_digest(root, str(jobs[job_name]), headings=True),
                status="PASS",
                fields={"found": 1, "job": job},
            )
        lines = [
            f"door\t{door_name}\t{spec.get('file') or ''}",
            f"job\t{job}\t{jobs[job_name]}",
        ]
        lines.extend(gate_lines())
        smoke_key = job if job in smokes else door_name
        lines.append(f"smokes\t{smokes.get(smoke_key, 'none')}")
        lines.append(f"flows\t{flows.get(job) or flows.get(door_name) or 'none'}")
        lines.append(f"read\t{jobs[job_name]} now (this job's doc)")
        siblings = [j for j in jobs if j != job_name]
        if siblings:
            lines.append(
                "also\tsibling jobs only if the task names them: "
                + ", ".join(f"{door_name}.{s}" for s in siblings)
            )
        return Found(lines=lines, status="PASS", fields={"found": 1, "job": job})

    if not door:
        lines = ["# doors in design/routes.yaml"]
        for name, spec in sorted(doors.items()):
            when = spec.get("read_when", "") if isinstance(spec, dict) else ""
            lines.append(f"door\t{name}\t{when}")
        lines.append("next\tpass --door NAME for a door card, or --job door.job for a job card")
        return Found(lines=lines, fields={"doors": len(doors)})

    spec = doors.get(door)
    if not isinstance(spec, dict):
        return Found(
            lines=[
                f'No door "{door}" in routes.yaml.',
                "Doors: " + ", ".join(sorted(doors)),
                "A door with no card is a new or undocumented system: plan it, do not guess.",
            ],
            fields={"found": 0},
        )
    jobs = spec.get("jobs") if isinstance(spec.get("jobs"), dict) else {}
    if digest:
        lines = _doc_digest(root, str(spec.get("file") or ""), headings=False)
        for job_path in jobs.values():
            lines.extend(_doc_digest(root, str(job_path), headings=False))
        return Found(lines=lines, status="PASS", fields={"found": 1, "door": door})
    lines = [
        f"door\t{door}\t{spec.get('file') or ''}",
        f"read_when\t{spec.get('read_when') or ''}",
    ]
    if jobs:
        for job_name, job_path in jobs.items():
            lines.append(f"job\t{door}.{job_name}\t{job_path}")
    else:
        lines.append("job\t(none)")
    lines.extend(gate_lines())
    lines.append(f"smokes\t{smokes.get(door, 'none')}")
    lines.append(f"flows\t{flows.get(door) or 'none'}")
    if len(jobs) >= 2:
        lines.append(
            f"read\tsurvey of several jobs: `gameright look route --digest --door {door}` "
            "(one line per doc); open a job doc only once its unit is chosen"
        )
    else:
        lines.append("read\topen the one job doc whose read_when matches the task; not its siblings")
    return Found(lines=lines, status="PASS", fields={"found": 1, "door": door})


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
# stat — file shape without a body dump
# --------------------------------------------------------------------------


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


# --------------------------------------------------------------------------
# changed — git state, sized
# --------------------------------------------------------------------------


def _git(root: Path, *argv: str) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *argv],
            capture_output=True, text=True, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return 1, ""
    return proc.returncode, proc.stdout


def _split_scope(scope: str | None) -> list[str]:
    if not scope:
        return []
    return [part.strip("/") for part in re.split(r"[,\s]+", scope) if part.strip("/")]


def _in_scope(rel: str, scope: list[str]) -> bool:
    if not scope:
        return True
    return any(rel == item or rel.startswith(item + "/") for item in scope)


def changed_list(
    root: Path,
    *,
    scope: str | None = None,
    since: str | None = None,
    history: str | None = None,
    per_path: int = 5,
    head: bool = False,
) -> Found:
    """Git-changed paths with on-disk bytes, or per-path change history."""
    if not root.is_dir():
        return _missing_root(root, "git changes")
    code, _out = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                "Changed-path lookups need a repo checkout; pass --root with one.",
            ],
            fields={"count": 0},
        )
    prefixes = _split_scope(scope)

    if history:
        paths = [p.strip("/") for p in re.split(r"[,\s]+", history) if p.strip("/")]
        lines = [f"# changed history: {len(paths)} path(s), {per_path} commit(s) each"]
        stamps: dict[str, int] = {}
        _dirty_code, dirty_out = _git(root, "status", "--porcelain")
        dirty = {
            line[3:].split(" -> ")[-1].strip().strip('"')
            for line in dirty_out.splitlines() if len(line) > 3
        }
        for rel in paths:
            if not (root / rel).exists():
                lines.append(f"{rel}  (no such path)")
                stamps[rel] = 0
                continue
            code, out = _git(
                root, "log", "-n", str(max(1, per_path)),
                "--format=%ct%x09%cs%x09%h%x09%s", "--", rel,
            )
            rows = [r.split("\t", 3) for r in out.splitlines() if code == 0 and r.count("\t") >= 3]
            stamps[rel] = int(rows[0][0]) if rows else 0
            note = " (uncommitted edits)" if rel in dirty else ""
            lines.append(f"{rel}{note}" + ("" if rows else "  no commits"))
            lines.extend(f"  {r[1]} {r[2]} {_clip(r[3], 100)}" for r in rows)
        if len(paths) > 1:
            ranked = sorted(paths, key=lambda p: -stamps[p])
            if stamps[ranked[0]] > stamps[ranked[1]]:
                days = (stamps[ranked[0]] - stamps[ranked[1]]) / 86400
                lines.append(
                    f"newer={ranked[0]} (last changed {days:.1f} days after {ranked[1]})"
                )
            else:
                lines.append("newer=same (same commit time): ask if the subjects do not settle it")
        return Found(lines=lines, fields={"paths": len(paths)})

    rows: list[tuple[int, str, str]] = []
    label = ""
    if since:
        code, sha = _git(root, "rev-parse", "--verify", f"{since}^{{commit}}")
        if code != 0 or not sha.strip():
            return Found(
                lines=[f'"{since}" is not a commit in this repo. Give a sha, tag, or branch.'],
                fields={"count": 0},
            )
        code, out = _git(root, "diff", "--name-status", "--find-renames", sha.strip(), "HEAD")
        if code != 0:
            return Found(lines=[f"git diff from {since} failed."], fields={"count": 0})
        seen: set[str] = set()
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            rel = parts[-1].strip().strip('"').replace("\\", "/")
            if rel in seen or not _in_scope(rel, prefixes):
                continue
            seen.add(rel)
            full = root / rel
            rows.append((full.stat().st_size if full.is_file() else 0, parts[0][:1], rel))
        label = f" since {since}"
    else:
        _code, out = _git(root, "status", "--porcelain", "--untracked-files=all")
        seen = set()
        for line in out.splitlines():
            if len(line) < 4:
                continue
            status, rest = line[:2], line[3:]
            rel = rest.split(" -> ")[-1].strip().strip('"').replace("\\", "/")
            if rel in seen or not _in_scope(rel, prefixes):
                continue
            seen.add(rel)
            full = root / rel
            if full.is_dir():
                continue
            rows.append((
                full.stat().st_size if full.exists() else 0,
                "D" if not full.exists() else status.strip(),
                rel,
            ))
    rows.sort(key=lambda row: (-row[0], row[2]))
    lines = [f"# changed{label}: {len(rows)} path(s)"]
    if prefixes:
        lines.append("scope=" + ",".join(prefixes))
    lines.append("state\tbytes\tpath")
    lines.extend(f"{state}\t{size}\t{rel}" for size, state, rel in rows)
    fields: dict = {"count": len(rows)}
    if head:
        _code, sha = _git(root, "rev-parse", "HEAD")
        lines.append(f"HEAD={sha.strip()}")
        _code, log = _git(root, "log", "-n", "10", "--oneline")
        lines.extend(f"  {entry}" for entry in log.splitlines())
        fields["head"] = sha.strip()[:12]
    return Found(lines=lines, fields=fields)


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def xref(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        xref_search(
            _root(ctx),
            str(getattr(ctx.args, "pattern", "") or ""),
            search_path=getattr(ctx.args, "path", None),
            include=getattr(ctx.args, "include", None) or "*",
            regex=bool(getattr(ctx.args, "regex", False)),
            expand=getattr(ctx.args, "expand", None),
        ),
    )


def func(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        func_lookup(
            _root(ctx),
            str(getattr(ctx.args, "name", "") or ""),
            path=getattr(ctx.args, "path", None),
            full=bool(getattr(ctx.args, "full", False)),
        ),
    )


def route(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        route_card(
            _root(ctx),
            door=getattr(ctx.args, "door", None),
            job=getattr(ctx.args, "job", None),
            digest=bool(getattr(ctx.args, "digest", False)),
            gates=bool(getattr(ctx.args, "gates", False)),
        ),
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


def facade(ctx) -> tuple[str, dict]:
    return _emit(ctx, facade_cluster(_root(ctx), str(getattr(ctx.args, "target", "") or "")))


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


def changed(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        changed_list(
            _root(ctx),
            scope=getattr(ctx.args, "scope", None),
            since=getattr(ctx.args, "since", None),
            history=getattr(ctx.args, "history", None),
            per_path=int(getattr(ctx.args, "per_path", 5) or 5),
            head=bool(getattr(ctx.args, "head", False)),
        ),
    )
