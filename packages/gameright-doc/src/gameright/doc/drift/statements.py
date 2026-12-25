from __future__ import annotations
import re
from pathlib import Path


DECLARATIONS = "design/drift.toml"


MAX_NAMED = 12


_LINK_RE = re.compile(r"\]\(([^)]+)\)")


_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


_HEADING_RE = re.compile(r"^(#{1,6})\s")


class _Statement:
    """One extraction of a fact: its value and its home."""

    def __init__(self, value: str, home: str, line: int | None) -> None:
        self.value = value
        self.home = home
        self.line = line

    def where(self) -> str:
        return f"{self.home}:{self.line}" if self.line else self.home


def _normalize(value: str, casefold: bool) -> str:
    value = value.strip()
    return value.casefold() if casefold else value


def _section_span(lines: list[str], heading: str) -> tuple[int, int] | None:
    """(start, end) line indexes of the section a heading opens, or
    None when the heading is absent. The section runs to the next
    heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    start = None
    for i, line in enumerate(lines):
        if start is None:
            if line.strip() == heading.strip():
                start = i
            continue
        match = _HEADING_RE.match(line)
        if match and len(match.group(1)) <= level:
            return start, i
    return (start, len(lines)) if start is not None else None


def _read_lines(root: Path, rel: str) -> list[str] | None:
    path = root / rel
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _glob_files(root: Path, glob: str) -> list[str]:
    """Root-relative posix paths of the files a glob matches, sorted."""
    return sorted(
        p.relative_to(root).as_posix()
        for p in root.glob(glob)
        if p.is_file()
    )


def _pattern_statements(
    root: Path,
    source: dict,
    regex: re.Pattern[str],
    casefold: bool,
    problems: list[str],
    class_name: str,
) -> list[_Statement]:
    """Every statement one pattern source states, or a problem named
    for each way the source cannot state the fact at all."""
    rel = source["file"]
    lines = _read_lines(root, rel)
    if lines is None:
        problems.append(
            f"class {class_name!r}: source file {rel} is missing; "
            "a declared home that is gone cannot state the fact")
        return []
    first, last = 0, len(lines)
    if source.get("section"):
        span = _section_span(lines, str(source["section"]))
        if span is None:
            problems.append(
                f"class {class_name!r}: {rel} has no section headed "
                f"{source['section']!r}; the source states nothing")
            return []
        first, last = span
    statements: list[_Statement] = []
    for i in range(first, last):
        for match in regex.finditer(lines[i]):
            statements.append(
                _Statement(_normalize(match.group(1), casefold), rel, i + 1))
    if not statements:
        problems.append(
            f"class {class_name!r}: {rel} states nothing matching "
            f"{source['pattern']!r}; a home that stops stating the fact "
            "would silently unguard it")
    return statements


def _compile(source: dict, problems: list[str], class_name: str) -> re.Pattern[str] | None:
    try:
        regex = re.compile(str(source["pattern"]))
    except re.error as exc:
        problems.append(
            f"class {class_name!r}: pattern {source['pattern']!r} does "
            f"not compile ({exc})")
        return None
    if regex.groups < 1:
        problems.append(
            f"class {class_name!r}: pattern {source['pattern']!r} "
            "captures no group; the first group is the statement")
        return None
    return regex
