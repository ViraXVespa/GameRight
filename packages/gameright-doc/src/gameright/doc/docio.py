"""Shared text I/O for the doc group: BOM/EOL-preserving reads and writes.

The demo's doc tools all funnel through one formatting library
(md_format_lib) whose core promise is that a surgical edit never
reformats the file around it: the file's byte-order mark and line
endings survive a read/write round trip untouched, and only the edited
lines change. This module is that promise, kept small: read a file into
LF-normalized, BOM-stripped text plus its presentation facts; write
text back out under a chosen EOL/BOM pair.

It also owns the doc group's path safety: a write target is resolved
against the tree root and refused when it escapes the tree or points
into ``.git`` — the doc commands edit a tree's documents, never its
VCS internals and never anything outside it.

And it holds the doc group's one markdown-table row parser
(``table_cells`` / ``table_pair``), so every command reads a table
row the same way.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class TextFile:
    """A file's text (LF-normalized, BOM stripped) and how to write it back."""

    text: str
    eol: str = "\n"  # "\r\n" or "\n": the file's own line ending
    bom: bool = False


def read_text(path: Path) -> TextFile:
    """Read ``path`` as UTF-8, remembering its BOM and dominant EOL."""
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig", errors="strict")
    eol = "\r\n" if "\r\n" in text else "\n"
    return TextFile(text=text.replace("\r\n", "\n").replace("\r", "\n"), eol=eol, bom=bom)


def render(text: str, *, eol: str = "\n", bom: bool = False) -> bytes:
    """Encode LF-normalized text under an EOL/BOM pair."""
    body = text.replace("\n", eol) if eol == "\r\n" else text
    return (b"\xef\xbb\xbf" if bom else b"") + body.encode("utf-8")


def table_cells(line: str) -> list[str]:
    """The cells of one markdown table row line: the line stripped,
    its outer pipes removed, split on the inner pipes, each cell
    stripped. The one cell splitter the doc group shares — tunables'
    row reads and scaffold's table finder both take their cells
    from here."""
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table_pair(line: str) -> tuple[str, str] | None:
    """A two-column markdown table row as (left, right), or None
    when the line is not a pipe row: it must open with a pipe and
    close with one (trailing whitespace allowed). The right cell
    is everything after the first inner pipe — inner pipes of its
    own survive verbatim, so a row of three or more cells folds
    into the pair the way the code map's rows have always read."""
    if not line.startswith("|"):
        return None
    left, sep, rest = line[1:].partition("|")
    if not sep:
        return None
    rest = rest.strip()
    if not rest.endswith("|"):
        return None
    return left.strip(), rest[:-1].strip()


class WriteError(OSError):
    """A write that could not land, in plain words.

    Raised by write_text when the destination's parent cannot be
    created (the path runs through an existing file, or into a
    place the process may not write) or the write itself fails:
    a raw OSError traceback with no RESULT line is not a refusal,
    so the doc builders convert this into their FAIL shape."""


def write_text(path: Path, text: str, *, eol: str = "\n", bom: bool = False) -> int:
    """Write text to ``path`` (parents created); returns the byte count."""
    data = render(text, eol=eol, bom=bom)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    except OSError as exc:
        raise WriteError(f"cannot write {path}: {exc.strerror or exc}") from exc
    return len(data)


def resolve_under(root: Path, rel: str) -> Path | None:
    """Resolve a write target inside ``root``; None when it must be refused.

    Refused: empty paths, anything that resolves outside the tree, and
    anything under a ``.git`` folder. Read-only inputs (a file holding
    replacement text) do not go through here — see patch._arg_text.
    """
    if not rel or not rel.strip():
        return None
    cand = Path(rel)
    base = root.resolve()
    target = (cand if cand.is_absolute() else base / cand).resolve()
    try:
        inside = target.relative_to(base)
    except ValueError:
        return None
    if ".git" in inside.parts:
        return None
    return target
