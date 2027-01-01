from __future__ import annotations
import re
from pathlib import Path
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)


# The version-heading shapes derivation recognizes in a CHANGELOG.md:
# the historical ``## 1.2.3`` (with any suffix, e.g. `` — 2026-01-01``),
# the ``v``-prefixed ``## v1.2.3``, and Keep-a-Changelog's bracketed
# ``## [1.2.3]`` / ``## [v1.2.3]`` — the bracketed form is the one the
# assembler emits since issue #850. Recognition is read-only: a foreign
# heading is read as the version it names, never rewritten.
_HEADING_SHAPE_RES = (
    re.compile(r"^## (\d+)\.(\d+)\.(\d+)\b"),
    re.compile(r"^## v(\d+)\.(\d+)\.(\d+)\b"),
    re.compile(r"^## \[v?(\d+)\.(\d+)\.(\d+)\]"),
)


# A heading that *looks* like a version heading — its text starts with
# a digit, ``v`` + digit, or ``[`` + digit / ``[v`` — but matches no
# recognized shape. When a changelog carries such headings and no
# recognized one, derivation refuses (see base_from) rather than
# silently falling back to the git tags.
_VERSION_LIKE_HEADING_RE = re.compile(r"^## (?:\d|v\d|\[\d|\[v)")


CHANGELOG_REL = "CHANGELOG.md"


UNRELEASED_REL = "changelog/unreleased"


PYPROJECT_REL = "pyproject.toml"


_PYPROJECT_VERSION_RE = re.compile(r'(?m)^(version\s*=\s*")(\d+\.\d+\.\d+)(")')


_INIT_VERSION_RE = re.compile(r'(__version__\s*=\s*")(\d+\.\d+\.\d+)(")')


# The root metapackage's exact pins on the toolset distributions
# ("gameright-core==0.1.0"): part of the unified version line, so the
# stamper rewrites them with the release version and the lockstep
# check holds them to it. Matched only in the root pyproject. A pin
# may carry an extras bracket ("gameright-core[postgres]==0.3.9",
# GR #3076's complete-install form): the bracket stands inside the
# first group, so the stamper's rewrite keeps it standing and the
# pin's name reads without it.
_PIN_RE = re.compile(
    r'("(gameright(?:-[a-z0-9]+)*)(?:\[[a-z0-9,]+\])?==)(\d+\.\d+\.\d+)(")'
)


def _read_changelog(path: Path) -> str:
    """Read a tree's CHANGELOG.md, refusing plainly when it cannot be
    read. The changelog is hand-edited, so a wrong-encoding or corrupt
    file is a user accident to name, never a traceback."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise EntryError(f"{CHANGELOG_REL} is not readable: {exc}") from None


def _heading_version(line: str) -> Version | None:
    """The version a single line names as a version heading, if it does."""
    for shape in _HEADING_SHAPE_RES:
        match = shape.match(line)
        if match:
            return Version(*(int(part) for part in match.groups()))
    return None


def changelog_versions(text: str) -> list[Version]:
    """Version headings in a CHANGELOG.md, newest first (file order)."""
    versions: list[Version] = []
    for line in text.splitlines():
        version = _heading_version(line)
        if version is not None:
            versions.append(version)
    return versions


def _unparseable_version_headings(text: str) -> list[str]:
    """Headings that look like version headings but parse as none.

    A ``## `` heading whose text starts with a digit, ``v`` + digit,
    or ``[`` + digit / ``[v`` announces a version; when it matches no
    recognized shape the changelog's intent is clear but unreadable,
    which derivation must name rather than step around.
    """
    return [
        line.strip()
        for line in text.splitlines()
        if _VERSION_LIKE_HEADING_RE.match(line) and _heading_version(line) is None
    ]


def _normalize(text: str) -> str:
    return " ".join(text.split())


def unreleased_bullets(text: str) -> list[str]:
    """The pending bullets of a legacy ``## Unreleased`` section.

    Older changelogs kept pending changes as bullets in the changelog
    itself. Those bullets are the records the entry files replace, so
    the change-set check can recognize one moving into an entry file.
    Returns whitespace-normalized bullet texts.
    """
    lines = text.splitlines()
    bullets: list[str] = []
    in_section = False
    current: list[str] | None = None
    for line in lines:
        if line.startswith("## "):
            if in_section:
                break
            in_section = line.strip().lower() == "## unreleased"
            continue
        if not in_section:
            continue
        if line.startswith("- "):
            if current is not None:
                bullets.append(_normalize(" ".join(current)))
            current = [line[2:]]
        elif current is not None and line.strip():
            current.append(line.strip())
        elif current is not None:
            bullets.append(_normalize(" ".join(current)))
            current = None
    if current is not None:
        bullets.append(_normalize(" ".join(current)))
    return [b for b in bullets if b]
