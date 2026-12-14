"""``gameright look context``: assemble a bounded context packet for a target.

This is the rebuild of the demo's slice.py packet idea as a first-class
command (CONVENTIONS.md): instead of a multi-step ritual that pasted
~152 KB of routing docs into a session, one call reads a declared set of
sources from a tree — routes, the codemap, the generated catalog, the
root docs, the design docs, and file names — and prints only the parts
that match the target, in priority order, inside a hard size cap. The
contract kit then applies the stdout budget on top, so the best material
is what survives on stdout and the full packet lands in the detail file.

``build_packet`` is pure (tree in, packet out) so it is testable without
the CLI; ``context`` is the thin handler the registry points at.

Sources are declared, not discovered by convention creep: the first
existing candidate wins, and absent sources are named in the packet —
never an error. An unknown target or a missing root still returns a
plain-words packet with status INFO, and a missing root is disclosed
in the packet's header block on every path — matched or not — so a
mistyped ``--root`` never reads like a bare tree's honest answer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.found import (
    _clip,
    _rel,
    _tree_root_or_refuse,
)

# Per-section caps. Together with MAX_PACKET_BYTES they keep the full
# packet ≲12 KB — the detail file included — versus the ~152 KB manual
# assembly this replaces.
MAX_COMMANDS = 8
MAX_ROUTE_BLOCKS = 10
MAX_CODEMAP_ROWS = 10
MAX_DOC_SECTIONS = 5
MAX_SECTION_LINES = 10
MAX_FILES = 20
MAX_LINE_CHARS = 240
MAX_PACKET_BYTES = 12_000

PRUNE_DIRS = {".git", "__pycache__", "_logs", ".venv", "node_modules"}


@dataclass
class Packet:
    """One assembled packet: printable lines plus what produced them."""

    lines: list[str] = field(default_factory=list)
    matches: int = 0
    found: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)


def _keywords(target: str) -> list[str]:
    """Search terms for a target: the whole phrase, then its long words."""
    phrase = target.strip().lower()
    keywords: list[str] = []
    if phrase:
        keywords.append(phrase)
    for word in re.findall(r"\w+", phrase):
        if len(word) >= 3 and word not in keywords:
            keywords.append(word)
    return keywords


def _score(text: str, keywords: list[str]) -> int:
    lowered = text.lower()
    return sum(lowered.count(keyword) for keyword in keywords)


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _first_existing(root: Path, candidates: list[str]) -> Path | None:
    for candidate in candidates:
        path = root / candidate
        if path.is_file():
            return path
    return None


def _command_lines(registry, keywords: list[str]) -> list[str]:
    if registry is None:
        return []
    scored = []
    for index, command in enumerate(registry.commands()):
        haystack = " ".join(
            [command.id, command.help, command.handler]
            + [f"{arg.name} {arg.help}" for arg in command.args]
        )
        hits = _score(haystack, keywords)
        if hits:
            scored.append((-hits, index, command))
    scored.sort(key=lambda item: (item[0], item[1]))
    return [
        _clip(f"  gameright {command.id} — {command.help}", MAX_LINE_CHARS)
        for _hits, _index, command in scored[:MAX_COMMANDS]
    ]


def _route_blocks(text: str, keywords: list[str]) -> list[list[str]]:
    """Matching route lines, each with its indent-ancestor key lines."""
    blocks: list[list[str]] = []
    stack: list[tuple[int, str]] = []  # (indent, key line) ancestors
    for raw in text.splitlines():
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if _score(raw, keywords):
            block = [line for _indent, line in stack] + [_clip(raw, MAX_LINE_CHARS)]
            blocks.append(block)
            if len(blocks) >= MAX_ROUTE_BLOCKS:
                break
        stripped = raw.strip()
        if stripped.endswith(":") or (":" in stripped and not stripped.startswith("- ")):
            stack.append((indent, _clip(raw, MAX_LINE_CHARS)))
    return blocks


def _codemap_rows(text: str, keywords: list[str]) -> list[str]:
    rows = []
    for raw in text.splitlines():
        if raw.strip() and _score(raw, keywords):
            rows.append(_clip(raw, MAX_LINE_CHARS))
            if len(rows) >= MAX_CODEMAP_ROWS:
                break
    return rows


def _parse_sections(text: str) -> list[tuple[str, list[str]]]:
    """Split markdown into (heading, body) sections on `#`–`###` headings."""
    sections: list[tuple[str, list[str]]] = []
    heading = ""
    body: list[str] = []
    for raw in text.splitlines():
        if re.match(r"^#{1,3}\s", raw):
            sections.append((heading, body))
            heading = raw.strip()
            body = []
        else:
            body.append(raw)
    sections.append((heading, body))
    return [(h, b) for h, b in sections if h or any(line.strip() for line in b)]


def _matching_sections(
    path: Path, root: Path, keywords: list[str]
) -> list[tuple[int, str, list[str]]]:
    """(score, packet-ready first line, body lines) per matching section."""
    text = _read(path)
    if text is None:
        return []
    rel = _rel(root, path)
    matched = []
    for heading, body in _parse_sections(text):
        hits = _score(heading + "\n" + "\n".join(body), keywords)
        if not hits:
            continue
        first = (
            _clip(f"{heading} ({rel})", MAX_LINE_CHARS)
            if heading
            else f"(top of {rel})"
        )
        excerpt = [
            _clip(line, MAX_LINE_CHARS) for line in body if line.strip()
        ][: MAX_SECTION_LINES - 1]
        matched.append((hits, first, excerpt))
    return matched


def _file_lines(root: Path, keywords: list[str]) -> list[str]:
    found: list[str] = []
    for dirpath, dirnames, filenames in os_walk_sorted(root):
        for name in filenames:
            rel = _rel(root, dirpath / name)
            if _score(rel, keywords):
                found.append(f"  {rel}")
                if len(found) >= MAX_FILES:
                    return found
    return found


def os_walk_sorted(root: Path):
    """os.walk with pruned dirs and deterministic (sorted) order."""
    import os

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name
            for name in dirnames
            if name not in PRUNE_DIRS and not name.endswith(".egg-info")
        )
        yield Path(dirpath), dirnames, sorted(filenames)


def build_packet(root, target: str, registry) -> Packet:
    """Assemble the context packet for ``target`` from the tree at ``root``."""
    root = Path(root)
    keywords = _keywords(target)
    packet = Packet()

    root_ok = root.is_dir()
    routes_path = _first_existing(root, ["design/routes.yaml"]) if root_ok else None
    codemap_path = (
        _first_existing(root, ["design/codemap.md", "design/code-map.md"])
        if root_ok
        else None
    )
    catalog_path = _first_existing(root, ["generated/catalog.md"]) if root_ok else None
    readme_path = _first_existing(root, ["README.md"]) if root_ok else None
    conventions_path = _first_existing(root, ["CONVENTIONS.md"]) if root_ok else None
    design_docs: list[Path] = []
    if root_ok and (root / "design").is_dir():
        design_docs = sorted(
            path
            for path in (root / "design").rglob("*.md")
            if path != codemap_path
        )

    for label, path in (
        ("design/routes.yaml", routes_path),
        ("design/codemap.md or design/code-map.md", codemap_path),
        ("generated/catalog.md", catalog_path),
        ("README.md", readme_path),
        ("CONVENTIONS.md", conventions_path),
    ):
        if path is not None:
            packet.found.append(_rel(root, path))
        else:
            packet.missing.append(label)
    if design_docs:
        packet.found.append(f"design/ ({len(design_docs)} doc(s))")
    else:
        packet.missing.append("design/*.md")

    header = [
        f"# Context packet: {target}",
        f"root: {root}",
    ]
    if not root_ok:
        # The disclosure rides in the header itself, on every path:
        # a packet that matched registry commands used to carry no
        # line saying the root does not exist, so a mistyped --root
        # read exactly like a bare tree's honest answer (issue #554).
        header.append(f"Root not found: {root} is not a directory.")
    header += [
        f"sources read: {', '.join(packet.found) if packet.found else 'none'}",
        f"sources missing: {', '.join(packet.missing) if packet.missing else 'none'}",
    ]

    if not keywords:
        packet.lines = header + [
            f'No matches for "{target}".',
            "Searched: commands, routes, codemap, docs, file names.",
            f"Missing sources: {', '.join(packet.missing) if packet.missing else 'none'}",
            "Try a single distinctive word from a command name, route, "
            "codemap row, doc heading, or file name.",
        ]
        return packet

    commands = _command_lines(registry, keywords)

    route_blocks: list[list[str]] = []
    if routes_path is not None:
        text = _read(routes_path)
        if text is not None:
            route_blocks = _route_blocks(text, keywords)

    codemap_rows: list[str] = []
    if codemap_path is not None:
        text = _read(codemap_path)
        if text is not None:
            codemap_rows = _codemap_rows(text, keywords)

    doc_sections: list[tuple[str, list[str]]] = []
    for path in (readme_path, conventions_path, catalog_path):
        if path is not None:
            for _hits, first, excerpt in _matching_sections(path, root, keywords):
                doc_sections.append((first, excerpt))
    design_scored = []
    for doc_index, path in enumerate(design_docs):
        for section_index, (hits, first, excerpt) in enumerate(
            _matching_sections(path, root, keywords)
        ):
            design_scored.append((-hits, doc_index, section_index, first, excerpt))
    design_scored.sort(key=lambda item: (item[0], item[1], item[2]))
    for _hits, _di, _si, first, excerpt in design_scored:
        doc_sections.append((first, excerpt))
    doc_sections = doc_sections[:MAX_DOC_SECTIONS]

    files = _file_lines(root, keywords) if root_ok else []

    packet.matches = (
        len(commands)
        + len(route_blocks)
        + len(codemap_rows)
        + len(doc_sections)
        + len(files)
    )

    if packet.matches == 0:
        lines = list(header)
        lines += [
            f'No matches for "{target}".',
            "Searched: "
            + (
                ", ".join(packet.found)
                if packet.found
                else "no sources (root unreadable)"
            )
            + "; also the live command registry and file names.",
            f"Missing sources: {', '.join(packet.missing) if packet.missing else 'none'}",
            "Try a single distinctive word from a command name, route, "
            "codemap row, doc heading, or file name.",
        ]
        packet.lines = lines
        return packet

    lines = list(header)
    if commands:
        lines.append("## Commands")
        lines.extend(commands)
    if route_blocks:
        lines.append("## Routes")
        for block in route_blocks:
            lines.extend(block)
    if codemap_rows:
        lines.append("## Codemap")
        lines.extend(codemap_rows)
    if doc_sections:
        lines.append("## Docs")
        for first, excerpt in doc_sections:
            lines.append(first)
            lines.extend(excerpt)
    if files:
        lines.append("## Files")
        lines.extend(files)

    # Global cap, applied in priority order: later (lower-priority) lines
    # are the ones that fall off, so the packet's best material survives.
    kept: list[str] = []
    used = 0
    for line in lines:
        cost = len(line.encode("utf-8")) + 1
        if kept and used + cost > MAX_PACKET_BYTES:
            break
        kept.append(line)
        used += cost
    packet.lines = kept
    return packet


def _default_root() -> Path:
    """The project tree the working directory stands in, by core's
    shared marker walk (``found._tree_root_or_refuse``), which
    refuses plainly when no ancestor carries a project marker.

    This handler used to keep a private copy of the old rule — walk
    up from this file to a .git entry, else a counted parent — which
    for a pip-installed package invented the venv's site-packages
    as the tree, the defect issue #137 fixed in ``found._root``.
    The copy is gone: one walk, one refusal."""
    return _tree_root_or_refuse(Path.cwd().resolve())


def context(ctx) -> tuple[str, dict]:
    """Handler for ``gameright look context``: build the packet and print it."""
    target = str(getattr(ctx.args, "target", "") or "")
    root_arg = getattr(ctx.args, "root", None)
    if root_arg:
        root = Path(str(root_arg)).expanduser()
    else:
        root = _default_root()
    packet = build_packet(root, target, ctx.registry)
    ctx.out.extend(packet.lines)
    missing = ",".join(packet.missing) if packet.missing else "none"
    return "INFO", {"target": target, "matches": packet.matches, "missing": missing}
