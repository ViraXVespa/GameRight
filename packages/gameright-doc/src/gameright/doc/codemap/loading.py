from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from gameright.core.doclayout import tree_path
from .format import MAP_REL, ROWS_REL, Row, parse_rows, posix
from .paths import _folder_ticks, _is_mapped, duplicate_rows, listed_file_paths


# ---------------------------------------------------------------------------
# builders — tree in, Found out (pure; the handler below is a thin adapter)
# ---------------------------------------------------------------------------


def map_source_rel(root: Path) -> str:
    """The file the tree's rows stand in: the authored rows
    source (ROWS_REL) when the tree carries the source/render
    split, else the map file itself, authored in place."""
    if tree_path(root, ROWS_REL).is_file():
        return ROWS_REL
    return MAP_REL


def map_source_path(root: Path) -> Path:
    return tree_path(root, map_source_rel(root))


def _missing_map(root: Path, action: str) -> Found:
    return Found(
        lines=[
            f"No code map at {MAP_REL} under {root}.",
            "The code map is the tree's system table: its rows stand "
            f"in {ROWS_REL} where the tree carries the source/render "
            f"split, else in {MAP_REL} — one row per system, live "
            "files as backtick-ticked paths.",
            "Nothing was read or changed. Pass --root with a tree that "
            "carries one (a game repo does).",
        ],
        status="FAIL",
        fields={"action": action, "found": 0, "error": "missing-code-map"},
    )


class _MapUnreadable(Exception):
    """The code map exists but is not readable UTF-8 text."""


def _unreadable_map(root: Path, action: str, detail: str) -> Found:
    return Found(
        lines=[
            f"The code map's rows under {root} are not readable UTF-8 text: {detail}",
            "The code map is a hand-authored markdown file; re-save it as UTF-8 and try again.",
            "Nothing was read or changed.",
        ],
        status="FAIL",
        fields={"action": action, "found": 0, "error": "unreadable-code-map"},
    )


def _load_rows(root: Path) -> tuple[list[Row], str] | None:
    path = map_source_path(root)
    if not path.is_file():
        return None
    try:
        text = docio.read_text(path).text
    except (OSError, UnicodeDecodeError) as exc:
        raise _MapUnreadable(str(exc)) from None
    return parse_rows(text), text


def _coverage(
    rows: list[Row], scripts: list[str], root: Path
) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """The check's diff, computed once for every reader (check
    itself, and the landing sync in codemapsync): the live
    scripts no row covers, the listed paths that do not exist,
    and the scripts standing in two rows."""
    listed = listed_file_paths(rows)
    listed_set = set(listed)
    folders = _folder_ticks(rows)
    unmapped = [
        s for s in scripts if not _is_mapped(posix(s), listed_set, folders)
    ]
    missing = [p for p in listed if not (root / p).is_file()]
    return unmapped, missing, duplicate_rows(scripts, rows)
