from __future__ import annotations
from gameright.core.protocolsrc import configured_owner
from pathlib import Path
from gameright.core.found import (
    _clip,
    _rel,
    _tree_root_or_refuse,
)
from gameright.core.doclayout import tree_path
from .limits import MAX_DOC_SECTIONS, MAX_PACKET_BYTES, Packet
from .sources import _codemap_rows, _command_lines, _file_lines, _first_existing, _keywords, _matching_sections, _read, _route_blocks


def build_packet(root, target: str, registry) -> Packet:
    """Assemble the context packet for ``target`` from the tree at ``root``."""
    root = Path(root)
    keywords = _keywords(target)
    packet = Packet()

    root_ok = root.is_dir()
    routes_path = _first_existing(root, ["design/routes.yaml"]) if root_ok else None
    codemap_path = (
        _first_existing(
            root,
            [
                "design/code-map-rows.md",
                "design/code-map.md",
                "design/codemap.md",
            ],
        )
        if root_ok
        else None
    )
    catalog_path = _first_existing(root, ["generated/catalog.md"]) if root_ok else None
    readme_path = _first_existing(root, ["README.md"]) if root_ok else None
    conventions_path = _first_existing(root, ["CONVENTIONS.md"]) if root_ok else None
    design_docs: list[Path] = []
    if root_ok and (tree_path(root, 'design')).is_dir():
        design_docs = sorted(
            path
            for path in (tree_path(root, 'design')).rglob("*.md")
            if path != codemap_path
        )

    for label, path in (
        ("design/routes.yaml", routes_path),
        ("design/code-map-rows.md or design/code-map.md", codemap_path),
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
        *([f"Root not found: {root} is not a directory."] if not root_ok else []),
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
            f"Unknown target: ask {configured_owner(root)}, never guess.",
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
    status = "INFO" if packet.matches > 0 else "FAIL"
    return status, {"target": target, "matches": packet.matches, "missing": missing}
