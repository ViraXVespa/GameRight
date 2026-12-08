"""``gameright doc changelog``: the repo's changelog mechanics, as one command.

This repo adopts the changelog scheme settled for the game repos
(``protocol/changelog-mechanics.md`` in WhatDwellsBelow), on its own
independent semver:

- Every change carries exactly one **entry file** in
  ``changelog/unreleased/``, named ``M.m.p-<slug>.md`` for the version it
  will release as. The entry declares a **bump** (major / minor / patch)
  and whether it **ships** — whether it changes the tools' behavior for
  the game repos that consume them (``ship: yes``) or is repo-internal
  (``ship: no``). There are no exempt changes.
- The version is **derived, never stamped**: the newest version heading
  in ``CHANGELOG.md`` (the reviewed, ordered record of releases; the
  ``v*`` tags are placed from it, and are the fallback while the
  changelog has no version heading yet) raised by the largest pending
  bump. Headings are recognized in the common shapes — ``## 1.2.3``,
  ``## v1.2.3``, ``## [1.2.3]``, ``## [v1.2.3]`` — read as written,
  never rewritten; a heading that looks like a version but parses as
  none makes derivation refuse, naming it, instead of falling back
  to the tags in silence.
- A **release** assembles the pending entries into ``CHANGELOG.md``
  under the new version heading, writes the version into the package
  version files, and deletes the entry files. CI places the ``v<version>``
  tag on the release PR's merge commit.
- A version-line **restart** (a rename / new lineage) is declared, not
  derived: an entry carrying a ``reset: M.m.p`` header makes the release
  take exactly that version. All reset declarations in a pool must
  agree. The release check honors a declaration it can see (the entry
  was pending at the base); a restart whose entry was created and
  consumed by the release change itself is recognized by its shape —
  a new top version below the base, which no bump can produce — and
  validated for internal consistency instead. (GameRight's 0.1.0
  restart of 2026-12-07 is the first use, of the second kind: the tag
  set still carries the former lineage's tags, which is why the
  derivation base is the changelog's newest heading, not the largest
  tag.)

Three actions:

- ``check`` — validate the pending entries, or (with ``--diff`` /
  ``--range`` and ``--base-ref``, as CI runs it) one change set: exactly
  one well-formed new entry, or a well-formed release.
- ``next`` — print the derived next version and whether it ships.
- ``assemble`` — build a release in the tree (``--dry-run`` previews).

The pure functions (entry parsing, version arithmetic, change-set
validation, section rendering) take plain data so they are testable
without git; the thin git/file gathering lives in the handler helpers.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

BUMPS = ("patch", "minor", "major")  # in rising order of weight
_BUMP_WEIGHT = {name: i for i, name in enumerate(BUMPS)}

ENTRY_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
_VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
# The version-heading shapes derivation recognizes in a CHANGELOG.md:
# GameRight's own ``## 1.2.3`` (with any suffix, e.g. `` — 2026-01-01``),
# the ``v``-prefixed ``## v1.2.3``, and Keep-a-Changelog's bracketed
# ``## [1.2.3]`` / ``## [v1.2.3]``. Recognition is read-only: a foreign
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
# check holds them to it. Matched only in the root pyproject.
_PIN_RE = re.compile(r'("(gameright(?:-[a-z0-9]+)*)==)(\d+\.\d+\.\d+)(")')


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


def base_from(tags: list[str], changelog_text: str) -> tuple[Version, str]:
    """The base version a derivation starts from.

    The newest version heading in CHANGELOG.md wins: the changelog is
    the reviewed, ordered record of releases, and the release tags are
    placed from it. (Before 2026-12-07 the largest ``v*`` tag won; the
    GameRight restart inverted that — after a version-line restart the
    tag set still carries the superseded lineage's tags, so the largest
    tag is no longer the current line.) While the changelog has no
    version heading yet, the latest ``v*`` tag is the base — unless the
    changelog carries headings that look like version headings but
    parse as none: then the record means to name its versions and
    derivation refuses, naming the heading, instead of silently
    adopting the tag as the base.
    """
    versions = changelog_versions(changelog_text)
    if versions:
        return versions[0], "CHANGELOG.md"
    unparseable = _unparseable_version_headings(changelog_text)
    if unparseable:
        raise EntryError(
            "CHANGELOG.md has a heading that looks like a version "
            f"heading but does not parse as one: {unparseable[0]!r} "
            "(recognized shapes: ## 1.2.3, ## v1.2.3, ## [1.2.3], "
            "## [v1.2.3]); refusing to derive the base version from "
            "the git tags instead"
        )
    parsed: list[Version] = []
    for tag in tags:
        try:
            parsed.append(parse_version(tag))
        except EntryError:
            continue
    if parsed:
        latest = max(parsed, key=lambda v: (v.major, v.minor, v.patch))
        return latest, f"tag v{latest} (no changelog version yet)"
    raise EntryError("no base version: no v* tags and no version in CHANGELOG.md")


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


def parse_diff(text: str) -> list[tuple[str, str]]:
    """Parse ``git diff --name-status`` output into (status, path) pairs.

    Rename/copy lines (``R100 old new``) become a delete of the old path
    plus an add of the new one — the only shape the checks care about.
    """
    pairs: list[tuple[str, str]] = []
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0].strip()
        if not status:
            continue
        if status[0] in ("R", "C") and len(parts) >= 3:
            pairs.append(("D", parts[1].strip()))
            pairs.append(("A", parts[2].strip()))
        else:
            pairs.append((status[0], parts[-1].strip()))
    return pairs


@dataclass
class ChangeSet:
    """Everything the change-set check needs, gathered by the caller."""

    touched: list[Entry] = field(default_factory=list)  # added/modified entries
    added_names: set[str] = field(default_factory=set)  # filenames new in this change
    migrated: list[Entry] = field(default_factory=list)  # legacy records moved, not new
    removed: list[Entry] = field(default_factory=list)  # entries deleted (release)
    pending: list[Entry] = field(default_factory=list)  # entries in the new tree
    base_entry_names: set[str] = field(default_factory=set)
    changelog_changed: bool = False
    new_versions: list[Version] = field(default_factory=list)
    base_versions: list[Version] = field(default_factory=list)
    base: Version = Version(0, 0, 0)
    version_file: Version | None = None  # root pyproject version in the new tree
    problems: list[str] = field(default_factory=list)  # parse problems, pre-gathered


@dataclass
class Verdict:
    ok: bool
    mode: str  # "entry" | "release" | "invalid"
    problems: list[str]
    version: Version | None = None
    ships: bool | None = None
    migrated: int = 0


def _is_entry_path(path: str) -> bool:
    return path.startswith(UNRELEASED_REL + "/") and path.endswith(".md")


def check_changeset(cs: ChangeSet) -> Verdict:
    """Validate one change set against the scheme's rules.

    A normal change set carries exactly one new (or corrected) entry and
    deletes none. A release change set deletes pending entries, changes
    CHANGELOG.md, and leaves no entries pending; its new top version must
    be the base raised by the largest bump the consumed entries carried —
    or the restart target a consumed entry declares with ``reset:`` —
    and the package version file must match it.
    """
    problems = list(cs.problems)
    if cs.removed and cs.changelog_changed:
        mode = "release"
        if cs.touched:
            problems.append("a release adds no new entry, but this change adds one")
        if cs.pending:
            names = ", ".join(entry.name for entry in cs.pending)
            problems.append(f"a release leaves no entries pending, but found: {names}")
        derived = next_version(cs.base, cs.removed)
        restart = declared_reset(cs.removed)
        if (
            restart is None
            and derived is not None
            and cs.new_versions
            and (cs.new_versions[0].major, cs.new_versions[0].minor, cs.new_versions[0].patch)
            < (cs.base.major, cs.base.minor, cs.base.patch)
        ):
            # A new top version below the base cannot come from any
            # bump, so the release is a version-line restart whose
            # declaring entry was created and consumed by this same
            # change — invisible among the consumed entries, which are
            # read from the base. The check validates the restart's
            # internal consistency instead (top heading against the
            # version file below; the whole pool consumed, above).
            restart = cs.new_versions[0]
        expected = restart if restart is not None else derived
        if expected is None:
            problems.append("release deletes no parseable entries")
        else:
            if not cs.new_versions or cs.new_versions[0] != expected:
                got = str(cs.new_versions[0]) if cs.new_versions else "none"
                problems.append(
                    f"CHANGELOG.md's newest version is {got}; the consumed "
                    f"entries derive {expected}"
                )
            # A restart restarts the version line, so its target may
            # already head a section of the superseded lineage's record
            # below the new one; only derived versions must be new.
            if restart is None and expected in cs.base_versions:
                problems.append(f"version {expected} is already in CHANGELOG.md")
            if cs.version_file is not None and cs.version_file != expected:
                problems.append(
                    f"package version is {cs.version_file}; the release derives {expected}"
                )
        ships = any(entry.ship for entry in cs.removed)
        return Verdict(not problems, mode, problems, expected, ships, len(cs.migrated))
    if cs.removed:
        problems.append(
            "entries were deleted but CHANGELOG.md did not change — "
            "that is neither a change nor a release"
        )
        return Verdict(False, "invalid", problems)
    mode = "entry"
    if len(cs.touched) == 0:
        problems.append("no changelog entry: every change adds exactly one "
                        f"entry file in {UNRELEASED_REL}/")
    elif len(cs.touched) > 1:
        names = ", ".join(entry.name for entry in cs.touched)
        problems.append(f"more than one changelog entry in one change: {names}")
    for entry in cs.touched:
        if entry.name in cs.added_names and entry.name in cs.base_entry_names:
            problems.append(
                f"{entry.name}: filename collides with an entry already pending"
            )
    version = next_version(cs.base, cs.pending)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(not problems, mode, problems, version, ships, len(cs.migrated))


def render_section(version: Version, entries: list[Entry], date_str: str) -> str:
    """The CHANGELOG.md section for a release, entries in filename order."""
    lines = [f"## {version} — {date_str}", ""]
    for entry in sorted(entries, key=lambda e: e.name):
        summary_lines = entry.summary.splitlines()
        lines.append(f"- {summary_lines[0]}")
        for extra in summary_lines[1:]:
            lines.append(f"  {extra}" if extra.strip() else "")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def insert_section(changelog_text: str, section: str) -> str:
    """Insert a release section before the newest existing version section.

    The newest version section is the first heading any recognized
    shape parses — on a Keep-a-Changelog file that is the newest
    bracketed heading, so the new section lands above it rather than
    appended below the old record. Only a changelog with no version
    heading at all gets its first section appended at the end.
    """
    offset = 0
    for line in changelog_text.splitlines(keepends=True):
        if _heading_version(line) is not None:
            head = changelog_text[:offset]
            tail = changelog_text[offset:]
            return head.rstrip() + "\n\n" + section + "\n" + tail
        offset += len(line)
    return changelog_text.rstrip() + "\n\n" + section


# --- gathering (git + files); the handler's side of the module -------------


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def git_tags(root: Path) -> list[str]:
    out = _git(root, "tag", "--list", "v*")
    return out.split() if out else []


def _git_show(root: Path, ref: str, rel: str) -> str | None:
    return _git(root, "show", f"{ref}:{rel}")


def _require_base_ref(root: Path, base_ref: str) -> None:
    """Refuse an explicitly given base ref git cannot resolve.

    The check command verifies this in EVERY mode: in local mode
    (no --diff/--range) the ref is otherwise never consulted, so a
    garbage ref used to pass silently — the caller believed the
    check was anchored to that ref and nothing was (round-19
    audit F2)."""
    if _git(root, "rev-parse", "--verify", "--quiet", f"{base_ref}^{{commit}}") is None:
        raise EntryError(
            f"git could not read the base ref {base_ref!r} in {root}."
        )


def _package_version(root: Path) -> Version | None:
    pyproject = root / PYPROJECT_REL
    if not pyproject.is_file():
        return None
    return read_version_file(pyproject)


def gather_changeset(
    root: Path, diff_text: str, base_ref: str | None
) -> ChangeSet:
    """Build a ChangeSet from a name-status diff plus the tree at root.

    With ``base_ref``, base-side data (pending entry names and contents,
    the base CHANGELOG.md) is read from that git ref; without it, the
    working tree stands in for the base, which still catches malformed
    entries and missing-entry changes on a plain checkout. A base_ref
    git cannot resolve raises EntryError: an unreadable ref must not
    silently stand in as an empty base.
    """
    pairs = parse_diff(diff_text)
    unreleased = root / UNRELEASED_REL
    pending, problems = load_entries(unreleased)
    diff_added = {
        path.rsplit("/", 1)[-1]
        for status, path in pairs
        if status == "A" and _is_entry_path(path)
    }

    base_names: set[str] = set()
    base_entries: list[Entry] = []
    base_changelog = ""
    if base_ref:
        # An unreadable base ref would silently empty the base
        # side (no base entries, no base changelog) and change the
        # verdict's inputs; refuse instead, like an unreadable
        # --range.
        _require_base_ref(root, base_ref)
        listing = _git(root, "ls-tree", "--name-only", base_ref, UNRELEASED_REL + "/")
        if listing:
            base_names = {
                line.strip().rsplit("/", 1)[-1]
                for line in listing.splitlines()
                if line.strip().endswith(".md") and "README" not in line
            }
        for name in sorted(base_names):
            text = _git_show(root, base_ref, f"{UNRELEASED_REL}/{name}")
            if text is None:
                continue
            try:
                base_entries.append(parse_entry(name, text))
            except EntryError as exc:
                problems.append(f"(at base) {exc}")
        base_changelog = _git_show(root, base_ref, CHANGELOG_REL) or ""
    else:
        # No base ref: the tree stands in for the base, minus what the
        # diff itself adds (those names cannot "collide" with themselves).
        base_names = {entry.name for entry in pending} - diff_added
        base_entries = [e for e in pending if e.name in base_names]
        changelog_path = root / CHANGELOG_REL
        if changelog_path.is_file():
            base_changelog = _read_changelog(changelog_path)

    touched: list[Entry] = []
    added_names: set[str] = set()
    removed: list[Entry] = []
    changelog_changed = False
    pending_by_name = {entry.name: entry for entry in pending}
    base_by_name = {entry.name: entry for entry in base_entries}
    for status, path in pairs:
        if path == CHANGELOG_REL and status in ("A", "M", "D"):
            changelog_changed = True
        if not _is_entry_path(path):
            continue
        name = path.rsplit("/", 1)[-1]
        if status in ("A", "M") and name in pending_by_name:
            touched.append(pending_by_name[name])
            if status == "A":
                added_names.add(name)
        elif status == "D" and name in base_by_name:
            removed.append(base_by_name[name])
    # A name that is both at base and deleted was not also "touched".
    removed_names = {entry.name for entry in removed}
    touched = [entry for entry in touched if entry.name not in removed_names]

    # Migration bridge: an added entry whose summary is one of the base
    # changelog's own Unreleased bullets is an existing record moving
    # into an entry file, not a new change's entry. This can only fire
    # while a legacy Unreleased section exists at the base.
    legacy = set(unreleased_bullets(base_changelog))
    migrated: list[Entry] = []
    if legacy:
        kept: list[Entry] = []
        for entry in touched:
            if entry.name in added_names and _normalize(entry.summary) in legacy:
                migrated.append(entry)
            else:
                kept.append(entry)
        touched = kept

    changelog_path = root / CHANGELOG_REL
    new_text = _read_changelog(changelog_path) if changelog_path.is_file() else ""
    base, _source = base_from(git_tags(root), base_changelog)
    return ChangeSet(
        touched=touched,
        added_names=added_names,
        migrated=migrated,
        removed=removed,
        pending=pending,
        base_entry_names=base_names,
        changelog_changed=changelog_changed,
        new_versions=changelog_versions(new_text),
        base_versions=changelog_versions(base_changelog),
        base=base,
        version_file=_package_version(root),
        problems=problems,
    )


def _check_assemble_date(date_str: str) -> None:
    """Refuse an assemble date that is not a real YYYY-MM-DD calendar
    date: it is written verbatim into the permanent release heading
    (the headings version derivation reads back) in the same pass that
    deletes the entry files, so a garbage date would be baked into the
    record with no undo. The round-trip through ``date.isoformat``
    also refuses the shapes ``fromisoformat`` parses leniently
    (``20260101``, week dates, unpadded fields)."""
    try:
        parsed = date.fromisoformat(date_str)
    except ValueError:
        parsed = None
    if parsed is None or parsed.isoformat() != date_str:
        raise EntryError(
            f"assemble --date {date_str!r} is not a YYYY-MM-DD calendar "
            "date; nothing was assembled"
        )


def assemble(
    root: Path, date_str: str, *, dry_run: bool = False
) -> tuple[Version, bool, int, str]:
    """Assemble the pending entries into a release.

    Returns (version, ships, entry_count, section_text). Raises EntryError
    when there is nothing well-formed to release. With ``dry_run`` the
    tree is left untouched.
    """
    _check_assemble_date(date_str)
    unreleased = root / UNRELEASED_REL
    entries, problems = load_entries(unreleased)
    if problems:
        raise EntryError("; ".join(problems))
    if not entries:
        raise EntryError(f"no pending entries in {UNRELEASED_REL}/")
    changelog_path = root / CHANGELOG_REL
    changelog_text = _read_changelog(changelog_path)
    base, _source = base_from(git_tags(root), changelog_text)
    version = next_version(base, entries)
    assert version is not None  # entries is non-empty
    if declared_reset(entries) is None and version in changelog_versions(changelog_text):
        raise EntryError(f"version {version} is already in CHANGELOG.md")
    section = render_section(version, entries, date_str)
    ships = any(entry.ship for entry in entries)
    if not dry_run:
        changelog_path.write_text(
            insert_section(changelog_text, section), encoding="utf-8"
        )
        for entry in entries:
            (unreleased / entry.name).unlink()
        _stamp_version_files(root, version)
    return version, ships, len(entries), section


def discover_version_files(root: Path) -> list[Path]:
    """Every file in the tree that carries the unified version.

    Discovery-based, not a hard-coded list: the root ``pyproject.toml``
    and every ``packages/*/pyproject.toml`` with a static ``version``,
    plus every ``__init__.py`` under a ``src/`` tree that assigns
    ``__version__``. The unified version line is only real if the
    stamper's reach grows (and shrinks) with the tree — packages the
    split adds, renames, or folds away are covered automatically,
    with no path list to remember to update.
    """
    found: list[Path] = []
    pyprojects = [root / PYPROJECT_REL]
    packages = root / "packages"
    if packages.is_dir():
        pyprojects += sorted(packages.glob("*/pyproject.toml"))
    for pyproject in pyprojects:
        if pyproject.is_file() and _carries_version(pyproject, _PYPROJECT_VERSION_RE):
            found.append(pyproject)
    src_roots = [root / "src"]
    if packages.is_dir():
        src_roots += sorted(packages.glob("*/src"))
    for src in src_roots:
        if src.is_dir():
            for init in sorted(src.rglob("__init__.py")):
                if _carries_version(init, _INIT_VERSION_RE):
                    found.append(init)
    return found


def _carries_version(path: Path, pattern: re.Pattern) -> bool:
    """True when ``path`` reads as UTF-8 and matches the version pattern.

    A file that cannot be read as UTF-8 cannot be shown to carry the
    version, so discovery passes it by — the lockstep read reports it
    as carrying nothing, and the desync surfaces there instead of as
    a traceback mid-release."""
    try:
        return bool(pattern.search(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return False


def read_version_file(path: Path) -> Version | None:
    """The version a version file currently carries, if it carries one.

    A file that cannot be read as UTF-8 carries nothing readable, so
    it reports None — the lockstep posture: a desync surfaces as a
    disagreement, never as a traceback."""
    pattern = _INIT_VERSION_RE if path.name == "__init__.py" else _PYPROJECT_VERSION_RE
    try:
        match = pattern.search(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return parse_version(match.group(2)) if match else None


def metapackage_pins(root: Path) -> dict[str, Version | None]:
    """The root metapackage's exact pins: dist name -> pinned version.

    The metapackage is a pure dependency list over the toolset
    distributions at the unified version (exact ``==`` pins — matched
    versions are the supported configuration). The pins are part of
    the version line: the stamper rewrites them at release time, and
    the lockstep check below folds them in under
    ``pyproject.toml#<dist>`` keys.
    """
    pyproject = root / PYPROJECT_REL
    if not pyproject.is_file():
        return {}
    try:
        text = pyproject.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    return {
        match.group(2): parse_version(match.group(3))
        for match in _PIN_RE.finditer(text)
    }


def version_lockstep(root: Path) -> dict[str, Version | None]:
    """Every discovered version file (repo-relative) and its version.

    The lockstep test asserts the values all agree; a file the
    discovery finds but cannot read reports None, which disagrees
    with everything — a desync surfaces as a test failure, never as
    silent drift. The root metapackage's exact pins ride along under
    ``pyproject.toml#<dist>`` keys: a pin left behind by a release is
    the same desync as a stale version string.
    """
    lockstep = {
        path.relative_to(root).as_posix(): read_version_file(path)
        for path in discover_version_files(root)
    }
    for name, pinned in metapackage_pins(root).items():
        lockstep[f"{PYPROJECT_REL}#{name}"] = pinned
    return lockstep


def _stamp_version_files(root: Path, version: Version) -> None:
    """Write the released version into every discovered version file.

    This is the one place tooling writes a version, and it happens inside
    the release PR — reviewed like any other change — never after a merge.
    """
    for path in discover_version_files(root):
        pattern = (
            _INIT_VERSION_RE if path.name == "__init__.py" else _PYPROJECT_VERSION_RE
        )
        text = pattern.sub(rf"\g<1>{version}\g<3>", path.read_text(encoding="utf-8"))
        if path == root / PYPROJECT_REL:
            # The metapackage's exact pins are version carriers too:
            # a release that stamps the dists but not the pins would
            # publish an umbrella pointing at the previous line.
            text = _PIN_RE.sub(rf"\g<1>{version}\g<4>", text)
        path.write_text(text, encoding="utf-8")


# --- the handler ------------------------------------------------------------


def _resolve_root(ctx) -> Path:
    root_arg = getattr(ctx.args, "root", None)
    if root_arg:
        # Resolved, like found._root: a relative --root behaves
        # identically to the same root given absolutely.
        return Path(str(root_arg)).expanduser().resolve()
    # Default: the checkout holding this package — the nearest
    # ancestor of this file carrying the changelog layout. Core lives
    # at packages/gameright-core in the checkout, so walk up instead
    # of counting parents (the count changed in the core extraction).
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / CHANGELOG_REL).is_file() and (parent / "changelog").is_dir():
            return parent
    return here.parents[2]


def _diff_text(root: Path, ctx) -> str | None:
    diff_arg = getattr(ctx.args, "diff", None)
    if diff_arg:
        path = Path(str(diff_arg))
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise EntryError(f"diff file {path} is not readable: {exc}") from None
    range_arg = getattr(ctx.args, "range", None)
    if range_arg:
        diff = _git(root, "diff", "--name-status", str(range_arg))
        if diff is None:
            # An explicitly given range git cannot read must not be
            # folded into "no change set given": the caller would run
            # the weaker local check and could report PASS for a check
            # that never ran.
            raise EntryError(
                f"git could not read the range {str(range_arg)!r} in {root}."
            )
        return diff
    return None


def changelog(ctx) -> tuple[str, dict]:
    """Handler for ``gameright doc changelog``: check / next / assemble."""
    action = str(getattr(ctx.args, "action", "") or "")
    root = _resolve_root(ctx)
    unreleased = root / UNRELEASED_REL

    if action == "next":
        entries, problems = load_entries(unreleased)
        changelog_path = root / CHANGELOG_REL
        try:
            text = _read_changelog(changelog_path) if changelog_path.is_file() else ""
            base, source = base_from(git_tags(root), text)
        except EntryError as exc:
            ctx.out.line(str(exc))
            return "FAIL", {"action": "next"}
        # The base's origin rides in the RESULT fields, not only in
        # the body line above: a base taken from the git tags (the
        # fresh-repo fallback) must be visible to a caller reading
        # only the verdict.
        base_from_field = "tag" if source.startswith("tag ") else "changelog"
        version = next_version(base, entries)
        ctx.out.line(f"base: {base} (from {source})")
        ctx.out.line(f"pending entries: {len(entries)}")
        for problem in problems:
            ctx.out.line(f"problem: {problem}")
        if version is None:
            ctx.out.line("next version: none (nothing pending)")
            return ("FAIL" if problems else "INFO"), {
                "action": "next",
                "base": str(base),
                "base_from": base_from_field,
                "version": "none",
            }
        ships = any(entry.ship for entry in entries)
        ctx.out.line(f"next version: {version}")
        ctx.out.line(f"ships: {'yes' if ships else 'no'}")
        return ("FAIL" if problems else "INFO"), {
            "action": "next",
            "base": str(base),
            "base_from": base_from_field,
            "version": str(version),
            "ships": "yes" if ships else "no",
        }

    if action == "assemble":
        date_str = str(getattr(ctx.args, "date", "") or date.today().isoformat())
        dry_run = bool(getattr(ctx.args, "dry_run", False))
        try:
            version, ships, count, section = assemble(root, date_str, dry_run=dry_run)
        except EntryError as exc:
            ctx.out.line(str(exc))
            return "FAIL", {"action": "assemble"}
        except OSError as exc:
            ctx.out.line(f"assemble failed: {exc}")
            return "FAIL", {"action": "assemble"}
        ctx.out.extend(section.rstrip().splitlines())
        if dry_run:
            ctx.out.line("(dry run — nothing written)")
        else:
            ctx.out.line(
                f"assembled {count} entr{'y' if count == 1 else 'ies'} into "
                f"CHANGELOG.md as {version}; entry files deleted"
            )
        return "PASS", {
            "action": "assemble",
            "version": str(version),
            "ships": "yes" if ships else "no",
            "entries": count,
        }

    # action == "check"
    try:
        diff_text = _diff_text(root, ctx)
        base_ref = getattr(ctx.args, "base_ref", None)
        if base_ref:
            # An explicitly given base ref must resolve in every
            # mode — in local mode nothing else ever looks at it.
            _require_base_ref(root, str(base_ref))
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "check"}
    if diff_text is None:
        entries, problems = load_entries(unreleased)
        for problem in problems:
            ctx.out.line(f"problem: {problem}")
        ctx.out.line(f"pending entries: {len(entries)} (all well-formed)"
                     if not problems else f"pending entries: {len(entries)}")
        return ("FAIL" if problems else "PASS"), {
            "action": "check",
            "mode": "local",
            "entries": len(entries),
        }
    try:
        cs = gather_changeset(root, diff_text, str(base_ref) if base_ref else None)
        verdict = check_changeset(cs)
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "check"}
    if verdict.ok:
        ctx.out.line(f"change set ok ({verdict.mode})")
    if verdict.migrated:
        ctx.out.line(
            f"note: {verdict.migrated} existing record(s) moved from the "
            "changelog's Unreleased section into entry files (migration, "
            "not new entries)"
        )
    for problem in verdict.problems:
        ctx.out.line(f"problem: {problem}")
    fields: dict = {"action": "check", "mode": verdict.mode}
    if verdict.version is not None:
        fields["version"] = str(verdict.version)
    if verdict.ships is not None:
        fields["ships"] = "yes" if verdict.ships else "no"
    return ("PASS" if verdict.ok else "FAIL"), fields
