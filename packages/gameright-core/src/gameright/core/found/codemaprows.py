"""The code-map rows' composition: the rows file's head plus its
per-system fragments (GR #2493, census stage 11).

The authored rows of design/code-map-rows.md stand as fragments:
the head file keeps its prose and the table's header, and each
system's row line stands alone in design/code-map-rows.d/<slug>.md,
the slug the roadmap-axis rule (the system name before any ` — `
gloss, lowercased, every run of non-alphanumerics collapsed to one
hyphen). Every reader of the rows — the doc toolset's check, row,
sweep, patch and sync, the roadmap's evidence, core's status doors
and flow areas — composes the one text through this module, so a
landing that births or moves a system edits one fragment, never a
shared table its neighbours are also editing.

The composition refuses, in plain words: a row standing in the
head beside the fragments (a row stands in exactly one place), a
fragment carrying no row line or more than one, a fragment whose
row's slug is not the fragment's own name, and a system declared
by two fragments. The composed rows stand in fragment-name order;
the row set — each system's name and live cell — is the data, and
it is unchanged by the order.
"""
from __future__ import annotations

import re
from pathlib import Path


#: The rows' authored head, tree-relative, and its fragment folder.
ROWS_REL = "design/code-map-rows.md"
ROWS_FRAGMENTS_REL = "design/code-map-rows.d"


_SLUG_RUN = re.compile(r"[^a-z0-9]+")


def row_slug(system: str) -> str:
    """The fragment name a system's row rides under: the name
    before any ` — ` gloss, lowercased, every run of
    non-alphanumerics collapsed to one hyphen — the roadmap row
    axis's rule, which the status doors' map parse also states."""
    name = system.split(" — ", 1)[0].strip().lower()
    return _SLUG_RUN.sub("-", name).strip("-")


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_separator(cells: list[str]) -> bool:
    return bool(cells) and all(
        cell and set(cell) <= set("-: ") for cell in cells
    )


def _header_index(lines: list[str]) -> int:
    """The code-map table's header line index, or -1: the line
    whose first cell is System and whose second names Live —
    the grammar the doc toolset's parse states."""
    for index, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            continue
        cells = _cells(line)
        if (
            len(cells) >= 2
            and cells[0].lower() == "system"
            and "live" in cells[1].lower()
        ):
            return index
    return -1


def _row_lines(text: str) -> list[str]:
    """The table's row lines: the non-separator table lines
    below the header."""
    lines = text.splitlines()
    header = _header_index(lines)
    if header < 0:
        return []
    out: list[str] = []
    for line in lines[header + 1:]:
        if not line.lstrip().startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) >= 2 and not _is_separator(cells):
            out.append(line)
    return out


def _fragment_row_line(slug: str, text: str) -> tuple[str, str]:
    """(row line, problem): a fragment carries exactly one
    non-blank line, and it is a row line."""
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != 1:
        return "", (
            f"design/code-map-rows.d/{slug}.md carries "
            f"{len(lines)} non-blank lines — a fragment carries "
            "exactly one, its system's row line; a row stands "
            "in exactly one place, so split it or join it there"
        )
    line = lines[0]
    if not line.lstrip().startswith("|"):
        return "", (
            f"design/code-map-rows.d/{slug}.md carries no row "
            f"line — its one line does not open as a table row: "
            f"{line.strip()[:60]!r}"
        )
    cells = _cells(line)
    if len(cells) < 2 or not cells[0] or _is_separator(cells):
        return "", (
            f"design/code-map-rows.d/{slug}.md carries no row "
            "line — its one line is not a System | Live row"
        )
    return line, ""


def compose_rows_fragments(
    head_text: str, fragments: list[tuple[str, str]]
) -> tuple[str, str]:
    """(composed text, problem): the head's text with the
    fragments' row lines appended in fragment order. A problem
    refuses the composition whole; the composed text is then
    the head's, unread as rows."""
    if fragments and _row_lines(head_text):
        return head_text, (
            "design/code-map-rows.md carries rows of its own "
            "beside the fragments under design/code-map-rows.d/ "
            "— a row stands in exactly one place: move each "
            "row the head still carries into its system's "
            "fragment, or remove the fragments"
        )
    seen: dict[str, str] = {}
    row_lines: list[str] = []
    for slug, text in fragments:
        line, problem = _fragment_row_line(slug, text)
        if problem:
            return head_text, problem
        system = _cells(line)[0]
        if row_slug(system) != slug:
            return head_text, (
                f"design/code-map-rows.d/{slug}.md carries the "
                f"row for {system!r}, whose fragment name is "
                f"{row_slug(system)}.md — a fragment carries its "
                "own system's row; rename the fragment or move "
                "the row"
            )
        if system in seen:
            return head_text, (
                f"the system {system!r} is declared by two "
                f"fragments (design/code-map-rows.d/{seen[system]}.md "
                f"and design/code-map-rows.d/{slug}.md) — a row "
                "stands in exactly one place; keep one"
            )
        seen[system] = slug
        row_lines.append(line.rstrip())
    composed = head_text
    if composed and not composed.endswith("\n"):
        composed += "\n"
    if row_lines:
        composed += "\n".join(row_lines) + "\n"
    return composed, ""


def codemap_fragments_stand(root: Path) -> bool:
    """The tree carries the fragment form: the fragment folder
    stands under the tree."""
    return (root / ROWS_FRAGMENTS_REL).is_dir()


def read_codemap_fragments(
    root: Path,
) -> tuple[list[tuple[str, str]], str]:
    """(fragments, problem): the tree's fragments as (slug,
    text) pairs in name order; an empty list when the folder
    does not stand. A fragment that does not read refuses in
    plain words — never read as absent."""
    folder = root / ROWS_FRAGMENTS_REL
    if not folder.is_dir():
        return [], ""
    fragments: list[tuple[str, str]] = []
    for path in sorted(folder.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            return [], (
                f"the code-map fragment at "
                f"{ROWS_FRAGMENTS_REL}/{path.name} under {root} "
                f"is not readable UTF-8 text: {exc}"
            )
        fragments.append((path.stem, text))
    return fragments, ""


def read_codemap_rows(root: Path) -> tuple[str | None, str]:
    """(text, problem): the tree's code-map rows text, composed
    from the head and its fragments where they stand. (None, "")
    when the head does not stand — the map's absence is the
    callers' standing missing form, not a refusal."""
    head = root / ROWS_REL
    if not head.is_file():
        return None, ""
    try:
        head_text = head.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return None, (
            f"the code-map rows at {ROWS_REL} under {root} are "
            f"not readable UTF-8 text: {exc}"
        )
    fragments, problem = read_codemap_fragments(root)
    if problem:
        return None, problem
    if not fragments:
        return head_text, ""
    return compose_rows_fragments(head_text, fragments)


def codemap_rows_files(root: Path) -> list[Path]:
    """The files the rows' text composes from, standing ones
    only: the head, then each fragment in name order — the
    input set a hash or a census over the rows reads."""
    files: list[Path] = []
    head = root / ROWS_REL
    if head.is_file():
        files.append(head)
    folder = root / ROWS_FRAGMENTS_REL
    if folder.is_dir():
        files += sorted(folder.glob("*.md"))
    return files
