"""``gameright look`` find commands, generic half: the demo's find.py,
rebuilt on the registry.

The tools audit assigns find.py to the look group nearly whole — it is
"the read-only lookup set every Godot project wants". This module is
the generic half of that rebuild, the engine-free lookups any tree
wants whatever its engine:

    xref     text search (index first; --expand lists one file's hits)
    func     one GDScript or Python declaration, nothing around it
    route    one routes.yaml door or job card (or the door list)
    stat     bytes / lines / BOM / EOL / indent for a path, no body dump
    changed  git-changed paths with sizes, or per-path change history

The Godot third of the original module — scenes, facade, scripts, the
.tscn/.gd-shaped lookups — lives in the Godot toolset's
``gameright.godot.look`` since step 5; the two halves share nothing
but the helpers in ``gameright.core.found`` (step 4.0), and the tiny
``_emit`` adapter is duplicated in both on purpose, so neither half
imports the other. ``look context`` lives in the sibling ``context``
module; ``look summary``'s handler is core's session module.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log/
gd_lib stack and on PyYAML-shaped route loading; here everything is
stdlib-only (routes.yaml is read by the small subset parser in core's
``found`` module), every command takes ``--root`` the way
``look context`` does, and every missing or unknown target degrades to
a plain-words INFO result with exit 0 instead of the demo's hard
failures. One demo mode is deliberately dropped: ``changed
--prior-week`` belongs to the game repos' Grok Build week system,
which this repo does not inherit (CONVENTIONS.md).

The builders are pure (tree in, lines out) so they are testable without
the CLI; the handlers at the bottom are thin registry adapters.
"""
from __future__ import annotations

from gameright.core.protocolsrc import configured_owner

import fnmatch
import re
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
from gameright.core.doclayout import tree_path


# xref: at or below this many hits they print directly; above it the
# answer is a per-file index and --expand drills into one file.
XREF_FLAT_HITS = 30
XREF_MAX_FILES = 20
XREF_COLLECT_FILES = 600
XREF_SCAN_HITS = 3000
XREF_DEFAULT_PATHS = ("scripts", "scenes", "tools", "design", "data")
# The default names above split in two: scripts/, scenes/ and tools/
# presume where a tree's code lives (the Godot layout's code homes),
# while design/ and data/ hold a tree's design record and data files
# whatever its layout. A tree that declares code_roots in
# design/routes.yaml replaces the code-shaped names with its declared
# roots — the same declaration the code map, script-cap and the lint
# group already honour — and keeps the content names: the
# declaration says where the code lives, not where the docs or data
# live, and both real declaring trees keep xref targets in design/
# (issue #183).
XREF_CONTENT_PATHS = ("design", "data")

FUNC_PREVIEW_LINES = 20


# --------------------------------------------------------------------------
# xref — text search
# --------------------------------------------------------------------------


def _declared_code_roots(root: Path) -> tuple[list[str] | None, str]:
    """(declared roots, problem); (None, "") when the tree declares none.

    Presence is design/routes.yaml carrying a code_roots key at all:
    core's code_roots() folds "undeclared" into its own default roots,
    so it cannot answer this question alone. The values are validated
    by code_roots() itself, so a broken declaration comes back as its
    problem — reported, never silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return None, problem
    if not isinstance(data, dict) or "code_roots" not in data:
        return None, ""
    return code_roots(root)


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
        # An explicit --path names the whole search universe; the
        # tree's declaration is not consulted at all.
        bases = [root / search_path]
    else:
        declared, problem = _declared_code_roots(root)
        if problem:
            return Found(
                lines=[
                    "design/routes.yaml declares this tree's code roots, "
                    f"but they could not be read: {problem}",
                    "Fix the declaration (a top-level code_roots list of "
                    "tree-relative directories) or remove it to search "
                    "the default folders. Nothing was searched.",
                ],
                fields={"pattern": pattern, "hits": 0, "files": 0},
            )
        if declared is None:
            names: tuple[str, ...] = XREF_DEFAULT_PATHS
        else:
            # The declared roots lead, in declaration order; the
            # content names follow in their legacy relative order.
            # dict.fromkeys dedupes (a root may itself be design/ or
            # data/) without reordering.
            names = tuple(dict.fromkeys([*declared, *XREF_CONTENT_PATHS]))
        bases = [root / name for name in names if (root / name).exists()]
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
# func — GDScript and Python declarations
# --------------------------------------------------------------------------


_GD_DECL = re.compile(
    r"^(?P<indent>\t*)(?:static\s+)?(?:func|const|var|signal|enum|class_name)\s+"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
)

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
                status="FAIL",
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
            status="FAIL",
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


# --------------------------------------------------------------------------
# route — routes.yaml door / job cards
# --------------------------------------------------------------------------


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
    routes_path = tree_path(root, 'design') / "routes.yaml"
    if not root.is_dir():
        return _missing_root(root, "a route card")
    if not routes_path.exists():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Route cards need a tree that carries design/routes.yaml "
                "(the game repos do; this tools repo does not).",
            ],
            fields={"found": 0},
        )
    if not routes_path.is_file():
        return Found(
            lines=[
                "design/routes.yaml is a directory, not a file: no routes were read.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    data, problem = read_routes(routes_path)
    if problem:
        return Found(
            lines=[
                f"{problem}.",
                "Route cards read the routes mapping; fix the file so it "
                "parses as routes before asking for a card.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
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
        jobs, jobs_problem = routes_jobs(spec)
        if jobs_problem:
            return Found(
                lines=[
                    f'routes.yaml door "{door_name}": {jobs_problem}.',
                    "Job cards read the jobs mapping; write jobs as name: doc pairs.",
                ],
                status="FAIL",
                fields={"found": 0},
            )
        if not job_name or job_name not in jobs:
            owner = configured_owner(root)
            return Found(
                lines=[
                    f'error: unknown job "{job}" in routes.yaml.',
                    f"No job card = a new or undocumented area: plan it and ask {owner}, never guess.",
                ],
                status="FAIL",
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
        owner = configured_owner(root)
        return Found(
            lines=[
                f'error: unknown door "{door}" in routes.yaml.',
                f"No door = a new or undocumented system: plan it and ask {owner}, never guess.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    jobs, jobs_problem = routes_jobs(spec)
    if jobs_problem:
        return Found(
            lines=[
                f'routes.yaml door "{door}": {jobs_problem}.',
                "Job cards read the jobs mapping; write jobs as name: doc pairs.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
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


# --------------------------------------------------------------------------
# changed — git state, sized
# --------------------------------------------------------------------------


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
    code, _out, _err = _git(root, "rev-parse", "--git-dir")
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
        _dirty_code, dirty_out, _err = _git(root, "status", "--porcelain")
        dirty = {
            line[3:].split(" -> ")[-1].strip().strip('"')
            for line in dirty_out.splitlines() if len(line) > 3
        }
        for rel in paths:
            if not (root / rel).exists():
                lines.append(f"{rel}  (no such path)")
                stamps[rel] = 0
                continue
            code, out, _err = _git(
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
        code, sha, _err = _git(root, "rev-parse", "--verify", f"{since}^{{commit}}")
        if code != 0 or not sha.strip():
            return Found(
                lines=[f'"{since}" is not a commit in this repo. Give a sha, tag, or branch.'],
                fields={"count": 0},
            )
        code, out, _err = _git(root, "diff", "--name-status", "--find-renames", sha.strip(), "HEAD")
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
        _code, out, _err = _git(root, "status", "--porcelain", "--untracked-files=all")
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
        _code, sha, _err = _git(root, "rev-parse", "HEAD")
        lines.append(f"HEAD={sha.strip()}")
        _code, log, _err = _git(root, "log", "-n", "10", "--oneline")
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


def changed(ctx) -> tuple[str, dict]:
    down = git_stand_down(
        _root(ctx), "The changed list",
        "the read of what changed — there is no git "
        "history to read the change from",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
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
