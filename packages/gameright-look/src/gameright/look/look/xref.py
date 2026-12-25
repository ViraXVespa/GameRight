from __future__ import annotations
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
from .emit import _emit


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
