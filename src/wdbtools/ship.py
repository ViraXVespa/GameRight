"""``wdb ship``: release exports and publishing, rebuilt from release.py.

The tools audit assigns the demo's release.py to the ship group minus
the week ritual: ``wdb ship`` = release's web export / Pages / graphs.
What is NOT ported, deliberately:

- week-start / week-pin / ci-archive — the Grok Build week system
  stays with the game repos (decision 16); this repo versions
  independently and has no weeks.
- archives — archives stay with the demo repo (decision 10); the new
  game has no archive system.
- release.py changelog — superseded by ``wdb doc changelog``.
- graphs' file-level pages (game-full.html, tools-full.html) and the
  tools health bundle — the demo generates those with downloaded
  external tools (gdhealth's emerge page, py-code-visualizer, jscpd).
  The audit flags that network dependence as a sharp edge; this
  rebuild computes the same underlying data (groups, dependency
  edges, routes, imports) stdlib-only and publishes the two landing
  maps plus the machine-readable bundles behind them.

The batch, mirroring the demo's Pages pipeline (pages.yml):

    graphs      the generated group map (game.html) and route map
                (tools.html), plus game/graph.json, tools.json,
                and an index.html — all stdlib, no downloads
    hash        the pages-hash: a stable hash of the game-affecting
                export inputs, so Pages can skip a Godot export
    mips        enable texture mipmaps on 3D world imports (the
                pre-export flip the export step depends on)
    export      the Web export itself: mips, import, export,
                postexport, with every tracked-file side effect
                restored afterwards (the demo's export-web, minus
                --archives)
    postexport  stamp a Web export: build id from the binary,
                cache-busted shell, notes script, streamed music
    notes       copy version/changelog JSON onto a Pages site as
                loose data files plus a notes.js payload

Writers take ``--root`` like the look group; a tree that lacks what a
command needs degrades to plain-words INFO with exit 0, except where
shipping the result would be a genuine defect (a postexport stamp
missing its streamed music, an export step that fails) — those are
FAIL, in plain words.
"""
from __future__ import annotations

import ast
import hashlib
import html as html_mod
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath

from . import __version__
from .look import Found, _clip, _missing_root, _rel, _root

# ---------------------------------------------------------------------------
# graphs — shared helpers
# ---------------------------------------------------------------------------


def _glob_regex(pattern: str) -> re.Pattern:
    """Translate a gdhealth-style glob to a regex over posix paths.

    ``**/`` matches any number of leading folders (or none), ``**``
    any run including separators, ``*`` one path segment, ``?`` one
    non-separator character; everything else is literal.
    """
    out: list[str] = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def _matches(rel: str, patterns: list[str]) -> bool:
    return any(_glob_regex(p).match(rel) for p in patterns)


def _strip_toml_comment(line: str) -> str:
    in_str = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_str = not in_str
        elif ch == "#" and not in_str:
            return line[:i]
    return line


def _toml_string_lists(text: str) -> dict[str, dict[str, list[str]]]:
    """Parse the ``key = ["a", "b"]`` subset of TOML gdhealth.toml uses.

    Returns {section: {key: [strings]}}. Lists may span lines; other
    value shapes are ignored (gdhealth.toml only declares string
    lists for discovery and groups).
    """
    sections: dict[str, dict[str, list[str]]] = {}
    section = ""
    pending_key: str | None = None
    pending_text = ""
    for raw in text.splitlines():
        line = _strip_toml_comment(raw).strip()
        if pending_key is None:
            header = re.match(r"^\[([^\]]+)\]$", line)
            if header:
                section = header.group(1).strip()
                sections.setdefault(section, {})
                continue
            assign = re.match(r"^([A-Za-z0-9_.-]+)\s*=\s*(.*)$", line)
            if not assign:
                continue
            pending_key, pending_text = assign.group(1), assign.group(2)
        else:
            pending_text += " " + line
        if pending_text.count("[") <= pending_text.count("]"):
            values = re.findall(r'"([^"]*)"', pending_text)
            sections.setdefault(section, {})[pending_key] = values
            pending_key, pending_text = None, ""
    return sections


def parse_gdhealth(text: str) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """(include globs, exclude globs, {group: globs}) from gdhealth.toml."""
    parsed = _toml_string_lists(text)
    discovery = parsed.get("discovery", {})
    include = discovery.get("include") or ["**/*.gd"]
    exclude = discovery.get("exclude") or []
    groups = parsed.get("groups", {})
    return include, exclude, groups


def assign_group(rel: str, groups: dict[str, list[str]]) -> str:
    """First alphabetical group whose globs claim ``rel``.

    A group claims a file when a positive glob matches and no ``!``
    glob in the same group does — gdhealth.toml's carve-out rule.
    """
    for name in sorted(groups):
        globs = groups[name]
        positives = [g for g in globs if not g.startswith("!")]
        negatives = [g[1:] for g in globs if g.startswith("!")]
        if _matches(rel, positives) and not _matches(rel, negatives):
            return name
    return "ungrouped"


def discover_scripts(root: Path, include: list[str], exclude: list[str]) -> list[str]:
    """Repo-relative posix paths of the scripts the discovery globs select."""
    found: list[str] = []
    for path in root.rglob("*.gd"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if _matches(rel, include) and not _matches(rel, exclude):
            found.append(rel)
    return sorted(found)


_RES_RE = re.compile(r'(preload|load)\(\s*"res://([^"]+)"')
_EXTENDS_RE = re.compile(r'^\s*extends\s+"res://([^"]+)"', re.MULTILINE)
_CLASS_NAME_RE = re.compile(r"^\s*class_name\s+([A-Za-z_]\w*)", re.MULTILINE)


def parse_autoloads(project_text: str) -> dict[str, str]:
    """Autoload singleton name -> script path, from project.godot."""
    autoloads: dict[str, str] = {}
    in_section = False
    for line in project_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            in_section = stripped == "[autoload]"
            continue
        if not in_section:
            continue
        assign = re.match(r"^([A-Za-z_]\w*)\s*=\s*\"([^\"]*)\"", stripped)
        if assign:
            target = assign.group(2).lstrip("*")
            if target.startswith("res://"):
                autoloads[assign.group(1)] = target[len("res://"):]
    return autoloads


def script_edges(
    texts: dict[str, str],
    autoloads: dict[str, str],
) -> list[dict]:
    """File-to-file dependency edges between the discovered scripts.

    Kinds: preload / load / extends (explicit res:// references),
    class (a global ``class_name`` from another file used as an
    identifier), autoload (an autoload singleton used as an
    identifier). Conservative like gdhealth's scan: only references
    that resolve to a discovered file become edges, and each
    (from, to, kind) pair is reported once, at its first line.
    """
    known = set(texts)
    class_owner: dict[str, str] = {}
    own_class: dict[str, str] = {}
    for rel, text in texts.items():
        match = _CLASS_NAME_RE.search(text)
        if match:
            class_owner.setdefault(match.group(1), rel)
            own_class[rel] = match.group(1)
    class_patterns = {
        name: re.compile(rf"\b{re.escape(name)}\b")
        for name in class_owner
    }
    autoload_patterns = {
        name: re.compile(rf"\b{re.escape(name)}\b") for name in autoloads
    }

    edges: dict[tuple[str, str, str], int] = {}

    def add(frm: str, to: str, kind: str, line: int) -> None:
        if to in known and to != frm:
            key = (frm, to, kind)
            if key not in edges or line < edges[key]:
                edges[key] = line

    for rel, text in texts.items():
        lines = text.splitlines()
        for lineno, line in enumerate(lines, 1):
            for match in _RES_RE.finditer(line):
                add(rel, match.group(2), match.group(1), lineno)
            extends = re.match(r'\s*extends\s+"res://([^"]+)"', line)
            if extends:
                add(rel, extends.group(1), "extends", lineno)
        for name, pattern in class_patterns.items():
            if class_owner[name] == rel:
                continue
            match = pattern.search(text)
            if match:
                add(rel, class_owner[name], "class", text.count("\n", 0, match.start()) + 1)
        for name, pattern in autoload_patterns.items():
            target = autoloads[name]
            if target == rel:
                continue
            match = pattern.search(text)
            if match:
                add(rel, target, "autoload", text.count("\n", 0, match.start()) + 1)
    return [
        {"from": frm, "to": to, "kind": kind, "line": line}
        for (frm, to, kind), line in sorted(edges.items())
    ]


def cross_counts(
    edges: list[dict], owner_of: dict[str, str]
) -> tuple[dict[tuple[str, str], int], int]:
    """Aggregate file edges into (from-owner, to-owner) weights + total."""
    counts: dict[tuple[str, str], int] = {}
    total = 0
    for edge in edges:
        a, b = owner_of.get(edge["from"]), owner_of.get(edge["to"])
        if a and b and a != b:
            counts[(a, b)] = counts.get((a, b), 0) + 1
            total += 1
    return counts, total


# ---------------------------------------------------------------------------
# graphs — the map pages
# ---------------------------------------------------------------------------

_PAGE_STYLE = """body { font-family: system-ui, sans-serif; margin: 2rem auto;
  max-width: 84rem; padding: 0 1rem; color: #1f2328; }
h1 { margin-bottom: .2rem; }
.sub { color: #57606a; margin-top: 0; }
table { border-collapse: collapse; margin: 1rem 0; }
th, td { border: 1px solid #d0d7de; padding: .25rem .6rem; text-align: left; }
details { margin: .4rem 0; }
summary { cursor: pointer; font-weight: 600; }
ul { margin: .3rem 0 .8rem 1.2rem; padding: 0; }
svg text { font-family: system-ui, sans-serif; }
"""


def _map_page(
    *,
    title: str,
    counts_line: str,
    intro: str,
    nodes: dict[str, list[str]],
    edges: list[tuple[str, str, int]],
    unit: str,
    svg_id: str,
) -> str:
    """One self-contained map page: SVG diagram, summary table, file lists.

    Deterministic: nodes sit on a circle in (-size, name) order, so a
    regeneration over the same tree produces the same page.
    """
    names = sorted(nodes, key=lambda n: (-len(nodes[n]), n))
    width, height = 1200, 760
    cx, cy, ring = width / 2, height / 2, 290
    pos: dict[str, tuple[float, float]] = {}
    radius: dict[str, float] = {}
    for i, name in enumerate(names):
        angle = -math.pi / 2 + 2 * math.pi * i / max(len(names), 1)
        pos[name] = (cx + ring * math.cos(angle), cy + ring * math.sin(angle))
        radius[name] = min(58.0, 24 + 9 * math.sqrt(len(nodes[name])))

    out_w: dict[str, int] = {}
    in_w: dict[str, int] = {}
    for a, b, count in edges:
        out_w[a] = out_w.get(a, 0) + count
        in_w[b] = in_w.get(b, 0) + count

    svg: list[str] = [
        f'<svg id="{svg_id}" viewBox="0 0 {width} {height}" width="100%" '
        f'role="img" aria-label="{html_mod.escape(title)}">',
        '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M0,0 L10,5 L0,10 z" fill="#57606a"/></marker></defs>',
    ]
    for a, b, count in edges:
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1.0
        sx, sy = x1 + dx / dist * radius[a], y1 + dy / dist * radius[a]
        ex, ey = x2 - dx / dist * (radius[b] + 4), y2 - dy / dist * (radius[b] + 4)
        svg.append(
            f'<line x1="{sx:.0f}" y1="{sy:.0f}" x2="{ex:.0f}" y2="{ey:.0f}" '
            'stroke="#9aa4ae" stroke-width="1.2" marker-end="url(#arr)"/>'
        )
        svg.append(
            f'<text x="{(sx + ex) / 2:.0f}" y="{(sy + ey) / 2:.0f}" '
            'font-size="12" fill="#57606a" text-anchor="middle" '
            f'paint-order="stroke" stroke="#ffffff" stroke-width="3">{count}</text>'
        )
    for name in names:
        x, y = pos[name]
        svg.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{radius[name]:.0f}" '
            'fill="#eef2f5" stroke="#57606a"/>'
        )
        svg.append(
            f'<text x="{x:.0f}" y="{y + 5:.0f}" font-size="15" font-weight="700" '
            f'text-anchor="middle">{len(nodes[name])}</text>'
        )
        svg.append(
            f'<text x="{x:.0f}" y="{y + radius[name] + 16:.0f}" font-size="13" '
            f'text-anchor="middle">{html_mod.escape(name)}</text>'
        )
    svg.append("</svg>")

    rows = "\n".join(
        f"<tr><td>{html_mod.escape(name)}</td><td>{len(nodes[name])}</td>"
        f"<td>{out_w.get(name, 0)}</td><td>{in_w.get(name, 0)}</td></tr>"
        for name in names
    )
    sections = "\n".join(
        f"<details><summary>{html_mod.escape(name)} ({len(nodes[name])})</summary>"
        "<ul>"
        + "".join(f"<li><code>{html_mod.escape(p)}</code></li>" for p in nodes[name])
        + "</ul></details>"
        for name in names
    )
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{html_mod.escape(title)}</title>\n<style>{_PAGE_STYLE}</style>\n"
        "</head>\n<body>\n"
        f"<h1>{html_mod.escape(title)}</h1>\n"
        f'<p class="sub">{html_mod.escape(counts_line)}</p>\n'
        f"<p>{intro}</p>\n"
        + "\n".join(svg)
        + f"\n<table><tr><th>{html_mod.escape(svg_id)}</th><th>files</th>"
        f"<th>{unit} out</th><th>{unit} in</th></tr>\n{rows}\n</table>\n"
        f"<h2>Files by {html_mod.escape(svg_id)}</h2>\n{sections}\n"
        "<p class=\"sub\">Generated by <code>wdb ship graphs</code> "
        f"(wdbtools {__version__}); the machine-readable data is in the "
        "bundle next to this page.</p>\n</body>\n</html>\n"
    )


# ---------------------------------------------------------------------------
# graphs — game group map
# ---------------------------------------------------------------------------


def build_game_graph(root: Path) -> tuple[dict, dict[str, list[str]], int] | None:
    """The game graph model, or None when the tree has no gdhealth.toml.

    Returns (graph.json payload, {group: [files]}, cross-group total).
    """
    config = root / "gdhealth.toml"
    if not config.is_file():
        return None
    include, exclude, groups = parse_gdhealth(
        config.read_text(encoding="utf-8", errors="replace")
    )
    files = discover_scripts(root, include, exclude)
    texts: dict[str, str] = {}
    line_counts: dict[str, int] = {}
    for rel in files:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        texts[rel] = text
        line_counts[rel] = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
    project = root / "project.godot"
    autoloads = (
        parse_autoloads(project.read_text(encoding="utf-8", errors="replace"))
        if project.is_file()
        else {}
    )
    edges = script_edges(texts, autoloads)
    group_of = {rel: assign_group(rel, groups) for rel in files}
    by_group: dict[str, list[str]] = {}
    for rel in files:
        by_group.setdefault(group_of[rel], []).append(rel)
    _counts, cross_total = cross_counts(edges, group_of)
    payload = {
        "tool_name": "wdb ship graphs",
        "tool_version": __version__,
        "file_count": len(files),
        "files": [
            {
                "id": rel,
                "path": rel,
                "group": group_of[rel],
                "line_count": line_counts[rel],
            }
            for rel in files
        ],
        "edges": edges,
    }
    return payload, by_group, cross_total


# ---------------------------------------------------------------------------
# graphs — tools route map
# ---------------------------------------------------------------------------

_ROUTE_ROW_RE = re.compile(r"^\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$")
_TOKEN_RE = re.compile(r"`([^`]+)`")


def parse_tools_routes(
    root: Path,
) -> tuple[dict[str, list[str]], dict[str, str], list[str]] | None:
    """Routes from design/tools-code-map.md, or None when there is none.

    Returns (routes {name: [repo-relative files]}, file -> route,
    problems). The code map is the source of truth for routing (the
    demo's graphs command fails loudly on a bad map); the problems are
    reported in the caller's lines, and a file claimed twice goes to
    the first route in file order so the map still generates.
    """
    code_map = root / "design" / "tools-code-map.md"
    tools_dir = root / "tools"
    if not code_map.is_file() or not tools_dir.is_dir():
        return None
    routes: dict[str, list[str]] = {}
    for line in code_map.read_text(encoding="utf-8", errors="replace").splitlines():
        match = _ROUTE_ROW_RE.match(line)
        if not match:
            continue
        system, cell = match.group(1), match.group(2)
        if system in ("System", "") or set(system) <= {"-", " "}:
            continue
        files = sorted(
            {
                tok
                for tok in _TOKEN_RE.findall(cell)
                if tok.startswith("tools/") and tok.endswith(".py")
            }
        )
        routes[system] = files
    live = sorted(
        p.relative_to(root).as_posix()
        for p in tools_dir.rglob("*.py")
        if "__pycache__" not in p.parts and "retired" not in p.parts
    )
    route_of: dict[str, str] = {}
    problems: list[str] = []
    for name in sorted(routes):
        for rel in routes[name]:
            if rel in route_of:
                problems.append(f"in two rows: {rel} ({route_of[rel]}, {name})")
                continue
            route_of[rel] = name
            if not (root / rel).is_file():
                problems.append(f"listed but missing on disk: {rel} ({name})")
    for rel in live:
        if rel not in route_of:
            problems.append(f"live file in no row: {rel}")
    return routes, route_of, problems


def python_imports(path: Path) -> list[str]:
    """Dotted module names a Python file imports (as written, sorted)."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return []
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.add(node.module)
    return sorted(names)


def import_graph(tools_dir: Path) -> dict[str, list[str]]:
    """tools-relative file -> resolved tools-relative import targets.

    A name resolves when exactly one file in the tree matches it (by
    dotted path or by stem) — the demo codegraph's conservative rule:
    real edges only, package-import ambiguity dropped.
    """
    files = [
        p
        for p in tools_dir.rglob("*.py")
        if "__pycache__" not in p.parts
    ]
    index: dict[str, list[Path]] = {}
    for path in files:
        rel = path.relative_to(tools_dir)
        dotted = rel.with_suffix("").as_posix().replace("/", ".")
        for key in {dotted, path.stem}:
            index.setdefault(key, []).append(path)
    graph: dict[str, list[str]] = {}
    for path in files:
        src = path.relative_to(tools_dir).as_posix()
        targets: set[str] = set()
        for name in python_imports(path):
            candidates = index.get(name, [])
            if len(candidates) == 1:
                targets.add(candidates[0].relative_to(tools_dir).as_posix())
        graph[src] = sorted(targets)
    return graph


def build_tools_graph(
    root: Path,
) -> tuple[
    dict[str, list[str]], dict[str, list[str]], list[str], int, list[tuple[str, str, int]]
] | None:
    """(import map for tools.json, routes, problems, cross-route count,
    aggregated (from-route, to-route, count) edges)."""
    parsed = parse_tools_routes(root)
    if parsed is None:
        return None
    routes, route_of, problems = parsed
    tools_dir = root / "tools"
    raw_map = {
        p.relative_to(tools_dir).as_posix(): python_imports(p)
        for p in sorted(tools_dir.rglob("*.py"))
        if "__pycache__" not in p.parts
    }
    resolved = import_graph(tools_dir)
    counts: dict[tuple[str, str], int] = {}
    cross = 0
    for src, targets in resolved.items():
        src_route = route_of.get(f"tools/{src}")
        for target in targets:
            target_route = route_of.get(f"tools/{target}")
            if src_route and target_route and src_route != target_route:
                key = (src_route, target_route)
                counts[key] = counts.get(key, 0) + 1
                cross += 1
    edges = sorted((a, b, c) for (a, b), c in counts.items())
    return raw_map, routes, problems, cross, edges


# ---------------------------------------------------------------------------
# graphs — the command
# ---------------------------------------------------------------------------


def build_graphs(root: Path, out_dir: Path) -> Found:
    """Generate the graph bundle under ``out_dir`` from ``root``."""
    if not root.is_dir():
        return _missing_root(root, "the graph bundle")
    lines: list[str] = []
    written: list[str] = []
    game_info: tuple[int, int, int] | None = None
    tools_info: tuple[int, int, int] | None = None

    game = build_game_graph(root)
    tools = build_tools_graph(root)
    if game is None and tools is None:
        return Found(
            lines=[
                f"No graph sources under {root}.",
                "The game group map needs gdhealth.toml at the tree root; "
                "the tools route map needs design/tools-code-map.md and a tools/ folder.",
                "Point --root at a game repo (the demo has both).",
            ],
            fields={"found": 0},
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    if game is not None:
        payload, by_group, cross_total = game
        game_dir = out_dir / "game"
        game_dir.mkdir(parents=True, exist_ok=True)
        (game_dir / "graph.json").write_text(
            json.dumps(payload, indent=1) + "\n", encoding="utf-8"
        )
        written.append("game/graph.json")
        counts, _total = cross_counts(payload["edges"], {
            f["id"]: f["group"] for f in payload["files"]
        })
        edges = sorted((a, b, c) for (a, b), c in counts.items())
        counts_line = (
            f"{payload['file_count']} files · {len(by_group)} groups · "
            f"{cross_total} cross-group dependencies"
        )
        page = _map_page(
            title="Game group map",
            counts_line=counts_line,
            intro=(
                "Each circle is one group — an area of the game code, from "
                "<code>gdhealth.toml</code> (one group per routes.yaml door). "
                "Each arrow is dependencies from one group into another; its "
                "number is how many file-to-file dependency edges cross that way."
            ),
            nodes=by_group,
            edges=edges,
            unit="dependencies",
            svg_id="group",
        )
        (out_dir / "game.html").write_text(page, encoding="utf-8")
        written.append("game.html")
        game_info = (payload["file_count"], len(by_group), cross_total)
        lines.append(
            f"game group map: {counts_line} -> game.html + game/graph.json"
        )
    else:
        lines.append("game group map skipped: no gdhealth.toml at the tree root")

    if tools is not None:
        raw_map, routes, problems, cross, edges = tools
        (out_dir / "tools.json").write_text(
            json.dumps(raw_map, indent=2) + "\n", encoding="utf-8"
        )
        written.append("tools.json")
        routed = sum(len(paths) for paths in routes.values())
        file_count = len(raw_map)
        counts_line = (
            f"{file_count} Python files · {len(routes)} routes · "
            f"{routed} routed live files · {cross} cross-route imports"
        )
        nodes = {name: routes[name] for name in routes}
        page = _map_page(
            title="Tools route map",
            counts_line=counts_line,
            intro=(
                "Each circle is one route from <code>design/tools-code-map.md</code>. "
                "Each arrow is imports from one route into another; its number is "
                "how many file-to-file imports cross that way."
            ),
            nodes=nodes,
            edges=edges,
            unit="imports",
            svg_id="route",
        )
        (out_dir / "tools.html").write_text(page, encoding="utf-8")
        written.append("tools.html")
        tools_info = (file_count, len(routes), cross)
        lines.append(f"tools route map: {counts_line} -> tools.html + tools.json")
        for problem in problems[:8]:
            lines.append(f"route map problem: {problem}")
        if len(problems) > 8:
            lines.append(
                f"route map problems: {len(problems)} in total "
                "(the vendored tools/depthdriver subtree accounts for most "
                "unrouted files — it is an external tool, not a route)"
            )
    else:
        lines.append(
            "tools route map skipped: no design/tools-code-map.md (or no tools/ folder)"
        )

    links = []
    if game_info:
        links.append('<li><a href="game.html">Game group map</a></li>')
    if tools_info:
        links.append('<li><a href="tools.html">Tools route map</a></li>')
    index = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>Code graphs</title>\n"
        f"<style>{_PAGE_STYLE}</style>\n</head>\n<body>\n"
        "<h1>Code graphs</h1>\n"
        '<p class="sub">Generated by <code>wdb ship graphs</code>.</p>\n'
        "<ul>\n" + "\n".join(links) + "\n</ul>\n</body>\n</html>\n"
    )
    (out_dir / "index.html").write_text(index, encoding="utf-8")
    written.append("index.html")
    lines.append(f"wrote {len(written)} file(s) to {out_dir}: {', '.join(written)}")

    fields: dict = {"out": str(out_dir), "files_written": len(written), "found": 1}
    if game_info:
        fields.update(
            {"game_files": game_info[0], "groups": game_info[1], "cross": game_info[2]}
        )
    if tools_info:
        fields.update(
            {"tools_files": tools_info[0], "routes": tools_info[1], "imports": tools_info[2]}
        )
    return Found(lines=lines, status="PASS", fields=fields)


def graphs(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    out_arg = getattr(ctx.args, "out", None)
    if out_arg:
        out_dir = Path(str(out_arg)).expanduser()
        if not out_dir.is_absolute():
            out_dir = root / out_dir
    else:
        out_dir = root / "_out" / "graphs"
    found = build_graphs(root, out_dir)
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# hash — the Pages skip hash (the demo's pages-hash)
# ---------------------------------------------------------------------------

# The exact input set and digest the demo's pages-hash uses, so a hash
# from this command means the same thing as the demo's: changing any of
# these files, or anything under scripts/, scenes/, or assets/, changes
# the export; the baked notes files never do.
HASH_FILES = (
    "export_presets.cfg",
    "project.godot",
    "tools/release.py",
    "tools/lib/boot.py",
    "tools/lib/release/web_postexport.py",
    "tools/data/web_shell.html",
    "tools/lib/release/enable_texture_mips.py",
    "tools/lib/release/export_web.py",
    "tools/lib/release/publish_notes_site.py",
)
HASH_DIRS = ("scripts", "scenes", "assets")
HASH_NOTES_SKIP = {"scripts/data/version.json", "scripts/data/changelog.json"}
HASH_SKIP_PARTS = {".git", "_logs", "site", "docs", "_pages", ".godot"}


def _hash_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for rel in HASH_FILES:
        path = root / rel
        if path.is_file():
            out.append(path)
    for folder in HASH_DIRS:
        base = root / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(part in HASH_SKIP_PARTS for part in path.parts):
                continue
            if path.relative_to(root).as_posix() in HASH_NOTES_SKIP:
                continue
            out.append(path)
    out.sort(key=lambda p: p.relative_to(root).as_posix())
    return out


def game_hash(root: Path) -> tuple[str, int]:
    """(sha256 hexdigest, file count) over the game-affecting inputs."""
    digest = hashlib.sha256()
    files = _hash_files(root)
    for path in files:
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest(), len(files)


def build_hash(root: Path, out_file: Path | None) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the game hash")
    digest, count = game_hash(root)
    lines = [f"game_hash={digest} files={count}"]
    if count == 0:
        lines.append(
            "No game-affecting inputs found: this tree has none of "
            "export_presets.cfg, project.godot, scripts/, scenes/, assets/."
        )
        return Found(lines=lines, fields={"game_hash": digest, "files": 0, "found": 0})
    if out_file is not None:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(digest + "\n", encoding="utf-8")
        lines.append(f"hash written to {out_file}")
    lines.append(
        "Pages compares this hash with the cached export's: equal means "
        "the export on the site is still the build of this tree."
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={"game_hash": digest, "files": count, "found": 1},
    )


def hash_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    out_arg = getattr(ctx.args, "out", None)
    out_file = Path(str(out_arg)).expanduser() if out_arg else None
    found = build_hash(root, out_file)
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# mips — enable texture mipmaps (the demo's mips)
# ---------------------------------------------------------------------------

MIP_DIRS = ("sprites", "tiles", "props", "fx")  # under assets/
MIP_FLAG = "mipmaps/generate"
MIP_ON = "mipmaps/generate=true"


def _is_texture_import(text: str) -> bool:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("importer="):
            return stripped.split("=", 1)[1].strip().strip('"') == "texture"
    return False


def _enable_mips(text: str) -> tuple[str, str]:
    """Return (new_text, action): 'on' | 'already' | 'insert'.

    The demo's rule: inside [params], flip an off value to true, or
    insert the flag at the end of the section when it is absent.
    """
    lines = text.splitlines(keepends=True)
    if not lines:
        return text, "already"
    out: list[str] = []
    found = False
    changed = False
    in_params = False
    params_done = False
    for line in lines:
        raw = line.splitlines()[0] if line.endswith(("\n", "\r")) else line
        stripped = raw.strip()
        if stripped == "[params]":
            in_params = True
            out.append(line)
            continue
        if stripped.startswith("[") and stripped.endswith("]") and stripped != "[params]":
            if in_params and not found and not params_done:
                nl = "\r\n" if raw.endswith("\r") or line.endswith("\r\n") else "\n"
                out.append(MIP_ON + nl)
                found = True
                changed = True
                params_done = True
            in_params = False
            out.append(line)
            continue
        if stripped.startswith(MIP_FLAG + "="):
            found = True
            if stripped in ("mipmaps/generate=true", "mipmaps/generate=1"):
                out.append(line)
            else:
                ending = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
                out.append(MIP_ON + ending)
                changed = True
            continue
        out.append(line)
    if in_params and not found:
        nl = "\n"
        if lines and lines[-1].endswith("\r\n"):
            nl = "\r\n"
        elif lines and lines[-1].endswith("\n"):
            nl = "\n"
        out.append(MIP_ON + nl)
        changed = True
    new = "".join(out)
    if not changed:
        return text, "already"
    if MIP_FLAG + "=" in text:
        return new, "on"
    return new, "insert"


def _mip_imports(root: Path) -> list[Path]:
    found: list[Path] = []
    for name in MIP_DIRS:
        folder = root / "assets" / name
        if folder.is_dir():
            found.extend(sorted(folder.rglob("*.import")))
    return found


def apply_mips(root: Path, write: bool) -> tuple[dict[str, int], list[tuple[str, str]]]:
    """(counts by action, [(action, repo-relative path)] for changes)."""
    counts = {"on": 0, "insert": 0, "already": 0, "skip": 0}
    changed: list[tuple[str, str]] = []
    for path in _mip_imports(root):
        text = path.read_bytes().decode("utf-8")
        if not _is_texture_import(text):
            counts["skip"] += 1
            continue
        new, action = _enable_mips(text)
        counts[action] += 1
        if action in ("on", "insert"):
            changed.append((action, path.relative_to(root).as_posix()))
            if write and new != text:
                path.write_text(new, encoding="utf-8", newline="")
    return counts, changed


def build_mips(root: Path, check_only: bool) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the texture imports")
    paths = _mip_imports(root)
    if not paths:
        return Found(
            lines=[
                f"No .import files under the 3D asset folders in {root} "
                "(assets/sprites, assets/tiles, assets/props, assets/fx).",
                "There is nothing to flip; UI imports are left alone by design.",
            ],
            fields={"files": 0, "found": 0},
        )
    counts, changed = apply_mips(root, write=not check_only)
    lines = [f"{action}\t{rel}" for action, rel in changed]
    summary = (
        f"mipmaps generate=true flipped={counts['on']} inserted={counts['insert']} "
        f"already={counts['already']} skipped={counts['skip']} files={len(paths)}"
    )
    lines.append(summary)
    if check_only:
        if changed:
            lines.append(
                f"{len(changed)} import(s) would change — the export step "
                "flips these before exporting; a clean release tree has none pending."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={
                    "flipped": counts["on"],
                    "inserted": counts["insert"],
                    "already": counts["already"],
                    "files": len(paths),
                    "pending": len(changed),
                    "found": 1,
                },
            )
        lines.append("No import is waiting on the flip.")
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "flipped": counts["on"],
            "inserted": counts["insert"],
            "already": counts["already"],
            "files": len(paths),
            "found": 1,
        },
    )


def mips_command(ctx) -> tuple[str, dict]:
    found = build_mips(_root(ctx), bool(getattr(ctx.args, "check", False)))
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# postexport — stamp a Web export (the demo's postexport)
# ---------------------------------------------------------------------------

NOTES_SCRIPT = '<script src="data/notes.js"></script>'
DATA_FETCH = (
    "self.addEventListener('fetch',event=>{"
    "const u=event.request.url;"
    "if(u.includes('/data/')){"
    "event.respondWith(fetch(event.request).catch(()=>caches.match(event.request)));"
    "}});\n"
)
# Music the browser streams itself; export_presets.cfg keeps it out of
# the pck, so the stamp copies it next to the export.
DEFAULT_MUSIC = ("assets/audio/music_dungeon.mp3", "assets/audio/music_hub.wav")


def _version_label(root: Path) -> str:
    path = root / "scripts" / "data" / "version.json"
    if not path.is_file():
        return "dev"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "dev"
    label = str(data.get("label") or "").strip() if isinstance(data, dict) else ""
    return label if label else "dev"


def _binary_id(out_dir: Path, root: Path) -> str:
    """Cache id from the export binary (the demo's rule: id follows the
    binary, not the notes label); falls back to the version label."""
    digest = hashlib.sha256()
    found = False
    for name in ("index.pck", "index.wasm", "index.js"):
        path = out_dir / name
        if path.is_file():
            digest.update(name.encode("utf-8"))
            digest.update(path.read_bytes())
            found = True
    if found:
        return digest.hexdigest()[:16]
    return _version_label(root)


def _ensure_notes_script(text: str) -> str:
    if "data/notes.js" in text:
        return text
    if "</head>" in text:
        return text.replace("</head>", NOTES_SCRIPT + "</head>", 1)
    return NOTES_SCRIPT + text


def _patch_export_html(text: str, build_id: str) -> str:
    q = "?v=%s" % build_id

    def add_q(url: str) -> str:
        if "?" in url or url.startswith("data/"):
            return url
        return url + q

    text = re.sub(
        r'(src=")(index\.js)(")',
        lambda m: m.group(1) + add_q(m.group(2)) + m.group(3),
        text,
        count=1,
    )
    text = re.sub(
        r'(href=")(index\.(?:manifest\.json|icon\.png|apple-touch-icon\.png|png))(")',
        lambda m: m.group(1) + add_q(m.group(2)) + m.group(3),
        text,
    )
    text = re.sub(
        r'(\"serviceWorker\"\s*:\s*\")(index\.service\.worker\.js)(\")',
        lambda m: m.group(1) + add_q(m.group(2)) + m.group(3),
        text,
        count=1,
    )
    assign = "window.__wdbBuildId=%s;" % json.dumps(build_id)
    text, n = re.subn(
        r"window\.__wdbBuildId\s*=\s*(?:\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')\s*;",
        assign,
        text,
        count=1,
    )
    if not n:
        hook = "<script>" + assign + "</script>"
        if "</head>" in text:
            text = text.replace("</head>", hook + "</head>", 1)
        else:
            text = hook + text
    return _ensure_notes_script(text)


def _patch_service_worker(text: str, build_id: str) -> str:
    nxt = "WDB_%s" % build_id
    patched, n = re.subn(
        r"(const\s+CACHE_NAME\s*=\s*['\"])([^'\"]+)(['\"])",
        r"\g<1>%s\g<3>" % nxt,
        text,
        count=1,
    )
    if not n:
        patched, n = re.subn(
            r"(['\"])GODOT[^'\"]*(['\"])",
            r"\g<1>%s\g<2>" % nxt,
            text,
            count=1,
        )
        if n:
            text = patched
    else:
        text = patched
    if "/data/" not in text:
        text = DATA_FETCH + text
    return text


def stamp_export(
    out_dir: Path,
    root: Path,
    *,
    notes_only: bool = False,
    music: tuple[str, ...] = DEFAULT_MUSIC,
) -> Found:
    """Stamp the export in ``out_dir``. Returns FAIL (not a crash) when
    a streamed-music file the build plays is missing."""
    if not out_dir.is_dir():
        return Found(
            lines=[
                f"Export folder not found: {out_dir} is not a directory.",
                "Point the command at a Godot Web export (the folder holding index.html).",
            ],
            fields={"found": 0},
        )
    html_path = out_dir / "index.html"
    if notes_only:
        if html_path.is_file():
            html_path.write_text(
                _ensure_notes_script(html_path.read_text(encoding="utf-8")),
                encoding="utf-8",
                newline="\n",
            )
        return Found(
            lines=[f"notes script ensured in {out_dir} (notes-only stamp)"],
            status="PASS",
            fields={"build_id": "notes", "notes_only": 1, "found": 1},
        )
    missing = [rel for rel in music if not (root / rel).is_file()]
    if missing:
        return Found(
            lines=[
                "Streamed music is missing from the game tree, and the web "
                "build plays it from music/ next to the export:",
                *[f"  missing: {rel}" for rel in missing],
                "The stamp was NOT applied — shipping without it would "
                "ship a silent build.",
            ],
            status="FAIL",
            fields={"found": 1, "missing_music": len(missing)},
        )
    music_dir = out_dir / "music"
    music_dir.mkdir(exist_ok=True)
    for rel in music:
        src = root / rel
        (music_dir / src.name).write_bytes(src.read_bytes())
    build_id = _binary_id(out_dir, root)
    (out_dir / "build_id.txt").write_text(build_id + "\n", encoding="utf-8")
    if html_path.is_file():
        html_path.write_text(
            _patch_export_html(html_path.read_text(encoding="utf-8"), build_id),
            encoding="utf-8",
            newline="\n",
        )
    sw_path = out_dir / "index.service.worker.js"
    if sw_path.is_file():
        sw_path.write_text(
            _patch_service_worker(sw_path.read_text(encoding="utf-8"), build_id),
            encoding="utf-8",
            newline="\n",
        )
    return Found(
        lines=[
            f"stamped {out_dir} with build id {build_id}",
            f"music copied: {', '.join(Path(rel).name for rel in music)}",
            "index.html cache-busted (?v=), build id assigned, notes script ensured",
        ],
        status="PASS",
        fields={"build_id": build_id, "notes_only": 0, "found": 1},
    )


def postexport_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    target = Path(str(getattr(ctx.args, "target", ""))).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    music_arg = getattr(ctx.args, "music", None)
    music = (
        tuple(part.strip() for part in str(music_arg).split(",") if part.strip())
        if music_arg
        else DEFAULT_MUSIC
    )
    found = stamp_export(
        target,
        root,
        notes_only=bool(getattr(ctx.args, "notes_only", False)),
        music=music,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# notes — publish the notes data onto a site (the demo's notes-site)
# ---------------------------------------------------------------------------


def _load_json_object(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def publish_notes(root: Path, site: Path) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the notes data")
    version = _load_json_object(root / "scripts" / "data" / "version.json")
    changelog = _load_json_object(root / "scripts" / "data" / "changelog.json")
    missing = [
        rel
        for rel, data in (
            ("scripts/data/version.json", version),
            ("scripts/data/changelog.json", changelog),
        )
        if not data
    ]
    data_dir = site / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "version.json").write_text(
        json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (data_dir / "changelog.json").write_text(
        json.dumps(changelog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    payload = {"version": version, "changelog": changelog}
    (data_dir / "notes.js").write_text(
        "window.__wdbNotes = %s;\n" % json.dumps(payload, ensure_ascii=False),
        encoding="utf-8",
    )
    label = str(version.get("label") or "")
    entries = changelog.get("entries")
    entry_count = len(entries) if isinstance(entries, list) else 0
    lines = [
        f"notes published to {data_dir}: version.json, changelog.json, notes.js",
        f"label={label or '(none)'} entries={entry_count}",
    ]
    for rel in missing:
        lines.append(f"note: {rel} was missing or empty in the game tree; wrote {{}}")
    return Found(
        lines=lines,
        status="PASS",
        fields={"label": label, "entries": entry_count, "site": str(site), "found": 1},
    )


def notes_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    site_arg = getattr(ctx.args, "site", None)
    site = Path(str(site_arg)).expanduser() if site_arg else root / "site"
    if not site.is_absolute():
        site = root / site
    found = publish_notes(root, site)
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# export — the Web export (the demo's export-web, minus --archives)
# ---------------------------------------------------------------------------

_MCP_AUTOLOAD = re.compile(r"(?m)^_mcp_game_helper=.*\n")


def parse_presets(text: str) -> list[str]:
    """Preset names from export_presets.cfg, in file order."""
    names: list[str] = []
    in_preset = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            in_preset = stripped.startswith("[preset.")
            continue
        if in_preset:
            match = re.match(r'^name\s*=\s*"([^"]*)"', stripped)
            if match:
                names.append(match.group(1))
                in_preset = False
    return names


def _find_godot(explicit: str | None) -> Path | None:
    if explicit:
        path = Path(explicit).expanduser()
        return path if path.is_file() else None
    env = os.environ.get("GODOT_BIN")
    if env and Path(env).is_file():
        return Path(env)
    found = shutil.which("godot")
    return Path(found) if found else None


def _run_step(argv: list[str], timeout: int) -> tuple[int, str]:
    """Run one export step; returns (exit code, last output line)."""
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    except OSError as exc:
        return 126, str(exc)
    tail = (proc.stdout + proc.stderr).strip().splitlines()
    return proc.returncode, (tail[-1] if tail else "")


def run_export(
    root: Path,
    out_dir: Path,
    *,
    godot: str | None = None,
    preset: str = "Web",
    debug: bool = False,
    timeout: int = 900,
) -> Found:
    """The export pipeline: mips -> import -> export -> postexport.

    Side effects on the game tree are undone before returning: the
    .import files the mips flip changed are restored from snapshots,
    and the godot_ai autoload line stripped for the export is put
    back (a headless export with no addons/ would otherwise bake a
    missing autoload into the pack — the demo's reason for stripping).
    """
    if not root.is_dir():
        return _missing_root(root, "the export")
    presets_file = root / "export_presets.cfg"
    if not (root / "project.godot").is_file() or not presets_file.is_file():
        return Found(
            lines=[
                f"{root} is not a Godot project with export presets "
                "(project.godot / export_presets.cfg missing).",
                "There is nothing to export here; point --root at a game repo.",
            ],
            fields={"found": 0},
        )
    presets = parse_presets(presets_file.read_text(encoding="utf-8", errors="replace"))
    wanted = "Web Debug" if debug else preset
    if wanted not in presets:
        return Found(
            lines=[
                f"No preset named {wanted!r} in export_presets.cfg.",
                "Presets present: " + (", ".join(presets) if presets else "(none)"),
            ],
            fields={"found": 0, "preset": wanted},
        )
    exe = _find_godot(godot)
    if exe is None:
        return Found(
            lines=[
                "No Godot executable found (looked at --godot, $GODOT_BIN, "
                "and `godot` on PATH).",
                "Install Godot or pass --godot with the binary's path; "
                "nothing was exported.",
            ],
            fields={"found": 0, "preset": wanted},
        )

    lines: list[str] = [f"export {wanted!r} from {root} using {exe}"]
    snapshots: dict[Path, str] = {}
    for path in _mip_imports(root):
        snapshots[path] = path.read_bytes().decode("utf-8")
    project_path = root / "project.godot"
    project_original = project_path.read_text(encoding="utf-8")

    def restore() -> int:
        restored = 0
        for path, original in snapshots.items():
            if path.is_file() and path.read_bytes().decode("utf-8") != original:
                path.write_text(original, encoding="utf-8", newline="")
                restored += 1
        if project_path.read_text(encoding="utf-8") != project_original:
            project_path.write_text(project_original, encoding="utf-8")
        return restored

    failed_step = ""
    try:
        counts, changed = apply_mips(root, write=True)
        lines.append(
            f"step texture_mips flipped={counts['on']} inserted={counts['insert']}"
        )
        code, tail = _run_step(
            [str(exe), "--headless", "--path", str(root), "--import"], timeout
        )
        lines.append(f"step godot-import exit={code}" + (f" ({_clip(tail)})" if tail else ""))
        if code != 0:
            failed_step = "godot-import"
        else:
            stripped, n = _MCP_AUTOLOAD.subn("", project_original)
            if n:
                project_path.write_text(stripped, encoding="utf-8")
            out_dir.mkdir(parents=True, exist_ok=True)
            mode = "--export-debug" if debug else "--export-release"
            code, tail = _run_step(
                [
                    str(exe),
                    "--headless",
                    "--path",
                    str(root),
                    mode,
                    wanted,
                    str(out_dir / "index.html"),
                ],
                timeout,
            )
            lines.append(
                f"step godot-export exit={code}" + (f" ({_clip(tail)})" if tail else "")
            )
            if code != 0:
                failed_step = "godot-export"
    finally:
        restored = restore()
    lines.append(f"import sidecars restored={restored}")
    if failed_step:
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": failed_step},
        )
    stamp = stamp_export(out_dir, root)
    lines.extend(f"postexport: {line}" for line in stamp.lines)
    if stamp.status != "PASS":
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": "postexport"},
        )
    (out_dir / ".nojekyll").touch()
    files = sorted(
        f"{p.name} {p.stat().st_size}" for p in out_dir.iterdir() if p.is_file()
    )
    lines.append("files: " + ", ".join(files))
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "found": 1,
            "preset": wanted,
            "out": str(out_dir),
            "build_id": stamp.fields.get("build_id", ""),
        },
    )


def export_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    out_arg = getattr(ctx.args, "out", None)
    debug = bool(getattr(ctx.args, "debug", False))
    if out_arg:
        out_dir = Path(str(out_arg)).expanduser()
        if not out_dir.is_absolute():
            out_dir = root / out_dir
    elif debug:
        return _export_debug_needs_out(ctx)
    else:
        out_dir = root / "_out" / "web"
    found = run_export(
        root,
        out_dir,
        godot=getattr(ctx.args, "godot", None),
        preset=str(getattr(ctx.args, "preset", None) or "Web"),
        debug=debug,
        timeout=int(getattr(ctx.args, "timeout", 900) or 900),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _export_debug_needs_out(ctx) -> tuple[str, dict]:
    ctx.out.line(
        "--debug needs --out DIR (a scratch folder): _out/web/ ships the "
        "release export only, as in the demo."
    )
    return "INFO", {"found": 0}
