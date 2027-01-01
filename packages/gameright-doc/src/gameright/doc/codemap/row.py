from __future__ import annotations
from pathlib import Path
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from . import dbrows
from .format import Row, matches, posix
from .loading import _MapUnreadable, _RowsRefused, _load_rows, _missing_map, _refused_map, _unreadable_map
from .cm_rows import find_system


def _row_hits(rows: list[Row], needle: str) -> tuple[list[Row], list[str]]:
    """Listed script paths win. Otherwise one system name, or the
    ambiguous system names."""
    hits = [r for r in rows if matches(needle, r.listed)]
    if hits:
        return hits, []
    one = find_system(rows, needle)
    if one is not None:
        return [one], []
    n = needle.strip().lower()
    amb = [r.system for r in rows if n and n in r.system.lower()]
    if len(amb) > 1:
        return [], amb
    return [], []


def build_row(root: Path, needle: str) -> Found:
    """The one row for a script path or a system name."""
    if not root.is_dir():
        return _missing_root(root, "a code-map row")
    needle = posix(needle)
    if not needle:
        return Found(
            lines=[
                "Name a script path or a system name: "
                "`gameright doc code-map row --path scripts/foo/bar.gd` (or --path Dungeon).",
            ],
            fields={"action": "row", "found": 0, "matches": 0},
        )
    try:
        # The database form first (GR #3065): where the design
        # database stands for this tree, the rows are its typed
        # rows; the file form answers where none stands.
        loaded = dbrows.load_rows(root) or _load_rows(root)
    except _MapUnreadable as exc:
        return _unreadable_map(root, "row", str(exc))
    except _RowsRefused as exc:
        return _refused_map(root, "row", str(exc))
    if loaded is None:
        return _missing_map(root, "row")
    rows, _text = loaded
    hits, amb = _row_hits(rows, needle)
    lines = [
        f"# code-map row: {needle}",
        f"root: {root}",
        f"rows scanned: {len(rows)}  matches: {len(hits)}",
        "measure: parse the design/code-map.md table only; the rest of the map stays unread",
    ]
    if amb:
        lines += [
            "NO_ROW",
            f"{needle!r} matches more than one system: {', '.join(amb)}; "
            "pass a script path or an exact system name.",
            "systems: " + ", ".join(amb),
        ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"action": "row", "found": 0, "matches": 0},
        )
    if not hits:
        lines += [
            "NO_ROW",
            f"No code-map row lists {needle}. Pass a script path or a system "
            "name (`gameright doc code-map check` lists UNMAPPED scripts).",
        ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"action": "row", "found": 0, "matches": 0},
        )
    for r in hits:
        lines += [f"system: {r.system}", f"live: {r.live}"]
    if len(hits) > 1:
        lines.append(
            "note: more than one row lists this path — a file lives in exactly "
            "one row; `gameright doc code-map check` reports it as a duplicate."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={"action": "row", "found": 1, "matches": len(hits)},
    )
