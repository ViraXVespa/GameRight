from __future__ import annotations
import re
from dataclasses import dataclass


BUMPS = ("patch", "minor", "major")  # in rising order of weight


_BUMP_WEIGHT = {name: i for i, name in enumerate(BUMPS)}


# The Keep-a-Changelog categories an entry's ``kind:`` header
# declares — exactly the six the assembled file groups under
# (issue #850, audit R5). The header value is the lowercase
# name; the assembled section heads each group with the
# capitalized form.
KINDS = ("added", "changed", "deprecated", "removed", "fixed", "security")


ENTRY_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")


WORKING_RE = re.compile(r"^next-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")


_VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def is_working_name(name: str) -> bool:
    """True when a filename is a versionless working name
    (``next-<slug>.md``): an entry in flight whose chain number
    the landing step has not yet assigned (#655)."""
    return WORKING_RE.match(name) is not None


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
    label: Version | None  # the version in the filename — a label, not a
    # promise; None under a versionless working name, whose number the
    # landing step assigns (#655)
    slug: str
    bump: str  # major | minor | patch — the compatibility the change
    # declares: major = breaking, minor = additive, patch = fix (#851)
    ship: bool
    summary: str
    reset: Version | None = None  # declared version-line restart target
    kind: str | None = None  # the entry's Keep-a-Changelog category
    # (added | changed | deprecated | removed | fixed | security);
    # None only for an entry read under the category's migration
    # tolerance — see parse_entry

    @property
    def unlabelled(self) -> bool:
        """True when the entry carries no chain number: it stands
        under a versionless working name, awaiting the landing
        step's assignment."""
        return self.label is None


def parse_version(text: str) -> Version:
    match = _VERSION_RE.match(text.strip())
    if not match:
        raise EntryError(f"not a version: {text!r}")
    return Version(*(int(part) for part in match.groups()))


def apply_bump(version: Version, bump: str) -> Version:
    """Raise a version by one declared bump.

    A bump declares compatibility (issue #851, audit R6): major
    is a breaking change, minor an additive one, patch a fix.
    At 1.0 and beyond the deriver applies SemVer's arithmetic
    outright. Below 1.0 it applies SemVer §4's reading: the
    0.x line carries no stable-API contract, so the leftmost
    non-zero position carries the significance a major bump
    carries later — on a 0.y.z line a breaking or additive
    declaration steps the minor position, and on a 0.0.z line
    every declaration steps the patch position.
    """
    if bump not in BUMPS:
        raise EntryError(f"unknown bump {bump!r}; expected one of {BUMPS}")
    if version.major == 0:
        if version.minor == 0:
            return Version(0, 0, version.patch + 1)
        if bump == "patch":
            return Version(0, version.minor, version.patch + 1)
        return Version(0, version.minor + 1, 0)
    if bump == "major":
        return Version(version.major + 1, 0, 0)
    if bump == "minor":
        return Version(version.major, version.minor + 1, 0)
    return Version(version.major, version.minor, version.patch + 1)


def largest_bump(bumps: list[str]) -> str | None:
    if not bumps:
        return None
    return max(bumps, key=lambda b: _BUMP_WEIGHT[b])
