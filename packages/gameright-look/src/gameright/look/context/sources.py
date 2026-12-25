from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import (
    _clip,
    _rel,
    _tree_root_or_refuse,
)
from .limits import MAX_CODEMAP_ROWS, MAX_COMMANDS, MAX_FILES, MAX_LINE_CHARS, MAX_ROUTE_BLOCKS, MAX_SECTION_LINES, PRUNE_DIRS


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
