"""The changelog scheme's pending pool: entries and derivation.

The foundation ``gameright.core.changelog`` builds on, split out
so the change-set machinery stays within its size baseline: what
an entry file is, the version arithmetic, and what a pending
pool derives as.

Derivation has two modes (Vira's ruling, 2026-12-11 — #390).
**Sequential** (the default): each entry names the chain's next
step — the pending chain's end raised by its own bump — so a
pool reads as a sequence (0.3.0, 0.3.1, 0.3.2…) and the release
takes the last; the increment rides in the PR, so no bot commit
follows a merge and the version is right however the PR merged.
**Pooled** (a per-repo opt-in): every entry names the one derived
version — the base raised by the largest pending bump.

The mode is declared in ``changelog/mode`` beside the changelog
(one ``mode: pooled`` line); no declaration means sequential. An
unreadable declaration is a problem to name, never a silent fall
back. Migration keeps existing pools' names (the chain starts
from a pooled pool's derived version — see ``chain_head``).

A derivation reads one pool, and a pool read from one tree
cannot see entries standing on other in-flight branches: under
the sequential mode those entries renumber the chain when they
land, so a label derived from a stale pool is wrong by
construction (issue #564). The surfaces that derive therefore
name the pool they read: ``next`` and the change check anchor
to a base ref's pool with ``--base-ref`` — the base the check
judges a change set against — and every derivation states its
scope where it prints its answer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

BUMPS = ("patch", "minor", "major")  # in rising order of weight
_BUMP_WEIGHT = {name: i for i, name in enumerate(BUMPS)}

ENTRY_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
_VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")

class EntryError(ValueError):
    """An entry file (or the pending pool) is malformed."""


@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


@dataclass(frozen=True)
class Entry:
    """One parsed entry file."""

    name: str  # filename, e.g. "0.2.0-context-command.md"
    label: Version  # the version in the filename — a label, not a promise
    slug: str
    bump: str  # major | minor | patch
    ship: bool
    summary: str
    reset: Version | None = None  # declared version-line restart target


def parse_version(text: str) -> Version:
    match = _VERSION_RE.match(text.strip())
    if not match:
        raise EntryError(f"not a version: {text!r}")
    return Version(*(int(part) for part in match.groups()))


def apply_bump(version: Version, bump: str) -> Version:
    if bump == "major":
        return Version(version.major + 1, 0, 0)
    if bump == "minor":
        return Version(version.major, version.minor + 1, 0)
    if bump == "patch":
        return Version(version.major, version.minor, version.patch + 1)
    raise EntryError(f"unknown bump {bump!r}; expected one of {BUMPS}")


def largest_bump(bumps: list[str]) -> str | None:
    if not bumps:
        return None
    return max(bumps, key=lambda b: _BUMP_WEIGHT[b])


def parse_entry(name: str, text: str) -> Entry:
    """Parse one entry file's contents. Raises EntryError if malformed.

    Format: ``key: value`` header lines (``bump`` and ``ship`` required;
    ``reset`` optional), a blank line, then the plain-words summary.
    """
    match = ENTRY_RE.match(name)
    if not match:
        raise EntryError(
            f"{name}: filename must be M.m.p-<slug>.md (e.g. 0.2.0-my-change.md)"
        )
    label = Version(*(int(part) for part in match.groups()[:3]))
    slug = match.group(4)
    lines = text.splitlines()
    header: dict[str, str] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            break
        key, sep, value = line.partition(":")
        if not sep or key.strip() not in ("bump", "ship", "reset"):
            break
        header[key.strip()] = value.strip()
        index += 1
    summary = "\n".join(lines[index:]).strip()
    bump = header.get("bump", "")
    if bump not in BUMPS:
        raise EntryError(f"{name}: header needs 'bump: major|minor|patch'")
    ship_raw = header.get("ship", "")
    if ship_raw not in ("yes", "no"):
        raise EntryError(f"{name}: header needs 'ship: yes|no'")
    reset = None
    if "reset" in header:
        try:
            reset = parse_version(header["reset"])
        except EntryError:
            raise EntryError(
                f"{name}: header 'reset' must be a version (e.g. reset: 0.1.0)"
            ) from None
    if not summary:
        raise EntryError(f"{name}: summary is empty")
    return Entry(
        name=name,
        label=label,
        slug=slug,
        bump=bump,
        ship=ship_raw == "yes",
        summary=summary,
        reset=reset,
    )


def load_entries(unreleased: Path) -> tuple[list[Entry], list[str]]:
    """Parse every entry file in the unreleased folder.

    Returns (entries, problems): files that are not entries (README,
    .gitkeep) are skipped; files that look like entries but do not parse
    come back as problem strings, never an exception.
    """
    entries: list[Entry] = []
    problems: list[str] = []
    if not unreleased.is_dir():
        return entries, problems
    for path in sorted(unreleased.iterdir()):
        if path.suffix != ".md" or path.name == "README.md":
            continue
        try:
            entries.append(parse_entry(path.name, path.read_text(encoding="utf-8")))
        except EntryError as exc:
            problems.append(str(exc))
        except UnicodeDecodeError as exc:
            problems.append(f"{path.name}: not readable as UTF-8 ({exc})")
        except OSError as exc:
            problems.append(f"{path.name}: unreadable ({exc})")
    return entries, problems
def declared_version(entry: Entry) -> Version:
    """The version one entry declares for itself: its ``reset:``
    target when it carries one — a declaration wins outright, as
    it does in derivation — else the version its filename labels
    it for. The release check scopes a release's leftover entries
    by this declaration (issue #152)."""
    return entry.reset if entry.reset is not None else entry.label


def declared_reset(entries: list[Entry]) -> Version | None:
    """The version-line restart target declared by a pool, if any.

    An entry carrying a ``reset: M.m.p`` header declares that its
    release restarts the version line at exactly that version instead
    of deriving one. Every declaration in the pool must agree.
    """
    targets = {entry.reset for entry in entries if entry.reset is not None}
    if len(targets) > 1:
        raise EntryError(
            "conflicting reset declarations: "
            + ", ".join(sorted(str(target) for target in targets))
        )
    return targets.pop() if targets else None


def next_version(base: Version, entries: list[Entry]) -> Version | None:
    """The version a pool releases as; None when nothing pends.

    A declared reset wins outright; otherwise the base raised by the
    largest pending bump.
    """
    bump = largest_bump([entry.bump for entry in entries])
    if bump is None:
        return None
    reset = declared_reset(entries)
    if reset is not None:
        return reset
    return apply_bump(base, bump)


# --- derivation modes -------------------------------------------------

MODES = ("sequential", "pooled")
DEFAULT_MODE = "sequential"
MODE_NAME = "mode"  # the declaration file, in the changelog folder
_MODE_SHAPE = "'mode: sequential' or 'mode: pooled'"


def parse_mode_declaration(text: str) -> str:
    """The mode a ``changelog/mode`` declaration names.

    ``key: value`` lines in the entry-header shape: blank lines
    and ``#`` comments are free, exactly one line declares
    ``mode``. Anything else raises EntryError — an unreadable
    declaration refuses plainly, never derives as the default.
    """
    declared: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "mode":
            raise EntryError(
                f"changelog/mode: cannot read the line {line!r} — the "
                f"file holds one declaration line, {_MODE_SHAPE}"
            )
        if declared is not None:
            raise EntryError("changelog/mode declares the mode twice")
        declared = value.strip()
    if declared is None:
        raise EntryError(
            f"changelog/mode declares no mode: it must hold {_MODE_SHAPE}"
        )
    if declared not in MODES:
        raise EntryError(
            f"changelog/mode: mode must be 'sequential' or 'pooled', "
            f"not {declared!r}"
        )
    return declared


def read_mode(changelog_dir: Path) -> tuple[str, str | None]:
    """The derivation mode a changelog folder declares, as
    (mode, problem): no declaration file means the default, no
    problem; a file present but unreadable or malformed comes
    back as a problem string, so callers surface it instead of
    deriving silently."""
    path = changelog_dir / MODE_NAME
    if not path.is_file():
        return DEFAULT_MODE, None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return DEFAULT_MODE, f"changelog/mode is not readable: {exc}"
    try:
        return parse_mode_declaration(text), None
    except EntryError as exc:
        return DEFAULT_MODE, str(exc)
