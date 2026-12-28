from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from gameright.core.found.codemaprows import read_codemap_rows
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


class _RowsRefused(Exception):
    """The rows' composition refused, in plain words (GR
    #2493): a row standing in two places, a fragment carrying
    no row or the wrong system's — the composition's own
    refusal, carried to the readers as a failure, never read
    as absence."""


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
    """(rows, text) from the map's source, or None when the tree
    carries no code map at all. The source is the authored
    rows file where the tree carries the source/render split
    (GR #2027), else the map file itself — and where the rows
    stand as fragments (GR #2493), the text is the composition
    of the head and its fragments, read through core's found
    layer like every other reader of the rows. Raises
    _MapUnreadable when the file stands but cannot be read,
    and _RowsRefused when the composition refuses."""
    path = map_source_path(root)
    if not path.is_file():
        return None
    if map_source_rel(root) == ROWS_REL:
        text, problem = read_codemap_rows(root)
        if problem:
            raise _RowsRefused(problem)
        if text is None:
            return None
        return parse_rows(text), text
    try:
        text = docio.read_text(path).text
    except (OSError, UnicodeDecodeError) as exc:
        raise _MapUnreadable(str(exc)) from None
    return parse_rows(text), text


def _refused_map(root: Path, action: str, problem: str) -> Found:
    return Found(
        lines=[
            f"# code-map {action}: {map_source_rel(root)}",
            f"root: {root}",
            problem,
            "Nothing was read or changed.",
        ],
        status="FAIL",
        fields={"action": action, "found": 0, "error": "rows-refused"},
    )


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
