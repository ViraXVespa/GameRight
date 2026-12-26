"""What stands on disk, read for the route drift check
(issue #557, slice S3): the standing-surface half of
:mod:`gameright.core.routedrift`.

Three readers, one per marked-surface discipline the check
judges by:

- **Frame heads.** An incorporation frame is a marked-section
  file: the facts the profile declares stand above the
  owner-section marker, and the body below it is the
  project's, written by hand. The generated part — the part
  the drift check compares — is the head; these helpers find
  the marker and cut the head, and recognize a standing
  frame by the claim of origin in its head (how a removed
  profile's frames are found, wherever they stand).
- **The section's route lines.** The AGENTS.md starter
  section renders from the whole plan, but its route-derived
  lines — each route's router row, each profile's row, the
  Refactorer row, the profile addenda, the fall-back line —
  are a pure function of the declaration; the extraction
  below is the check's comparison set, taken identically
  from the standing section and from the render.
- **The leftover scan.** Every starter-owned route-family
  file standing in the tree that the declaration does not
  render: the protocol path family's files, the charter when
  it is not rendered, and any frame standing anywhere whose
  origin profile is no longer rendered there.

A fourth reader serves the skills placements (issue
#947): a placed skill is a whole rendering, not a frame,
so it is compared by its bytes in the check itself; what
stands here is its claim of origin — the provenance
comment skillplace renders under the frontmatter — and
the scan that finds a removed profile's placements by it.
"""
from __future__ import annotations

import re
from pathlib import Path

from .found import _rel, _walk
from .doclayout import relocate_rel, tree_path

# The two frame shapes' claims of origin (routegen renders
# both): a comment frame's head names its profile in the
# "laid down" sentence; a markdown frame names it in its
# second line. A standing file carrying either sentence —
# and an owner-section marker — is a starter frame, wherever
# it stands; that is how a removed profile's frames are found.
_FRAME_MARKERS = (
    re.compile(
        r"Laid down by `gameright setup starter` from the "
        r"([a-z0-9][a-z0-9-]*) profile"
    ),
    re.compile(
        r"The ([a-z0-9][a-z0-9-]*) profile's incorporation file, "
        r"laid down by `gameright setup starter`"
    ),
)

# A placed skill's claim of origin (skillplace renders it
# as an HTML comment under the frontmatter): the bundled
# skill it renders, its version and form, and the profile
# it was placed for. A standing SKILL.md carrying the claim
# is a starter placement, wherever it stands — that is how
# a removed profile's placements are found.
_PLACEMENT_MARKER = re.compile(
    r"Placed by `gameright setup starter` from the bundled "
    r"skill `[^`]+` \(v\d+, the [a-z]+ form\) for the "
    r"`([a-z0-9][a-z0-9-]*)` profile"
)

# A placed typed member's claim of origin (memberplace
# renders it as an HTML comment in an agent file, and as
# the provenance sentence in a hook's or mcp server's JSON
# record): the bundled artefact it renders, its version,
# and the profile it was placed for. A standing file
# carrying the claim is a starter placement of that type,
# wherever it stands (issue #1003).
_MEMBER_MARKER = re.compile(
    r"Placed by `gameright setup starter` from the bundled "
    r"(?:hook|agent|mcp server) `[^`]+` \(v\d+\) for the "
    r"`([a-z0-9][a-z0-9-]*)` profile"
)

# How much of a standing file the leftover scan reads: both
# frame shapes carry their claim of origin and their
# owner-section marker well inside this bound.
_SCAN_BYTES = 8192


def _owner_section_index(lines: list[str]) -> int | None:
    """The line index of a frame's owner-section marker.

    The markdown shape's marker is its ``## Owner section``
    heading; the comment shapes carry ``--- owner section:``
    inside the file's comment prefix. The frames' prose also
    *mentions* the owner section (the introduction explains
    it) — those lines are neither shape's marker, and the two
    tests below are what keep them from splitting the head.
    """
    for index, line in enumerate(lines):
        if line.startswith("## Owner section") or "--- owner section:" in line:
            return index
    return None


def _frame_head(text: str) -> str | None:
    """A frame's generated part: everything above the
    owner-section marker, trailing blank lines aside — or
    None when the text carries no marker (not standing as a
    frame at all). The head is read by lines (splitlines):
    the frame is a human-edited surface, and the line-ending
    form an editor saved it in — LF or CRLF — is not a facts
    difference (issue #946's W1 witness)."""
    lines = text.splitlines()
    index = _owner_section_index(lines)
    if index is None:
        return None
    return "\n".join(lines[:index]).rstrip()


def _frame_profile(text: str) -> str | None:
    """The profile a standing frame names as its origin, from
    its claim-of-origin sentence — or None when the text is
    not a starter frame (no claim, or no owner section: a
    prose quote of the first sentence is not a frame)."""
    if _owner_section_index(text.splitlines()) is None:
        return None
    for pattern in _FRAME_MARKERS:
        match = pattern.search(text)
        if match:
            return match.group(1)
    return None


def _route_lines(section: str) -> list[str]:
    """The route-derived lines of an AGENTS.md starter
    section: the router rows the declared routes and profiles
    render, the Refactorer row, the profile addenda, and the
    fall-back line that stands only when routes are declared.
    Every other line of the section renders from plan facts
    beyond the declaration (surfaces, modules) and is not the
    drift check's to re-derive."""
    lines: list[str] = []
    for line in section.splitlines():
        if line.startswith("| ") and (
            "protocol/route-" in line
            or "protocol/agent-" in line
            or "protocol/operator-" in line
            or "protocol/refactorer.md`" in line
        ):
            lines.append(line)
        elif line.startswith("**") and " addendum.** " in line:
            lines.append(line)
        elif line.startswith("If no row matches you, ask"):
            lines.append(line)
    return lines


def _standing_leftovers(
    root: Path, expected: dict[str, str]
) -> list[tuple[str, str | None]]:
    """(rel, frame profile or None) for every starter-owned
    route-family file standing in the tree that the
    declaration does not render: the protocol path family's
    files, the charter when it is not rendered, and any frame
    standing anywhere whose profile is no longer rendered
    there."""
    leftovers: dict[str, str | None] = {}
    protocol_dir = tree_path(root, 'protocol')
    if protocol_dir.is_dir():
        for pattern in ("route-*.md", "agent-*-setup.md", "operator-*.md"):
            for path in sorted(protocol_dir.glob(pattern)):
                rel = _rel(root, path)
                if rel not in expected:
                    leftovers[rel] = None
        refactorer = protocol_dir / "refactorer.md"
        charter = relocate_rel(root, "protocol/refactorer.md")
        if charter not in expected and refactorer.is_file():
            leftovers[charter] = None
    for dirpath, filenames in _walk(root):
        for name in filenames:
            path = dirpath / name
            rel = _rel(root, path)
            if rel in expected or rel in leftovers:
                continue
            try:
                head = path.read_bytes()[:_SCAN_BYTES].decode(
                    "utf-8", errors="ignore"
                )
            except OSError:
                continue
            profile = _frame_profile(head)
            if profile is not None:
                leftovers[rel] = profile
    return sorted(leftovers.items())


def _placement_profile(text: str) -> str | None:
    """The profile a standing placed skill names as its
    origin, from its claim-of-origin comment — or None when
    the text is not a starter placement."""
    match = _PLACEMENT_MARKER.search(text)
    return match.group(1) if match else None


def _standing_placement_leftovers(
    root: Path, expected: dict[str, str]
) -> list[tuple[str, str]]:
    """(rel, profile) for every starter-placed skill
    standing in the tree that the declaration does not
    render (issue #947): a SKILL.md anywhere whose claim of
    origin names a placement the current declaration no
    longer renders — the profile was removed, its skills
    directory moved, or the skill's placed form changed."""
    leftovers: list[tuple[str, str]] = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if name != "SKILL.md":
                continue
            path = dirpath / name
            rel = _rel(root, path)
            if rel in expected:
                continue
            try:
                head = path.read_bytes()[:_SCAN_BYTES].decode(
                    "utf-8", errors="ignore"
                )
            except OSError:
                continue
            profile = _placement_profile(head)
            if profile is not None:
                leftovers.append((rel, profile))
    return sorted(leftovers)


def _placement_leftover_line(rel: str, profile: str) -> str:
    """The report line for one leftover placed skill."""
    return (
        f"{rel} carries the skill placement the starter laid "
        f"down for the {profile} profile, but the declaration "
        "renders no such file — the profile, its skills "
        "placement, or the route its placement takes is no "
        "longer declared. Delete it by hand, or declare it "
        "again. Nothing was written."
    )


def _member_profile(text: str) -> str | None:
    """The profile a standing placed typed member names as
    its origin, from its claim of origin — or None when the
    text is not a typed-member placement."""
    match = _MEMBER_MARKER.search(text)
    return match.group(1) if match else None


def _standing_member_leftovers(
    root: Path, expected: dict[str, str]
) -> list[tuple[str, str]]:
    """(rel, profile) for every starter-placed typed member
    standing in the tree that the declaration does not
    render (issue #1003): a file carrying a typed member's
    claim of origin — an agent's markdown file, a hook's or
    mcp server's JSON record — that names a placement the
    current declaration no longer renders."""
    leftovers: list[tuple[str, str]] = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not (name.endswith(".md") or name.endswith(".json")):
                continue
            path = dirpath / name
            rel = _rel(root, path)
            if rel in expected:
                continue
            try:
                head = path.read_bytes()[:_SCAN_BYTES].decode(
                    "utf-8", errors="ignore"
                )
            except OSError:
                continue
            profile = _member_profile(head)
            if profile is not None:
                leftovers.append((rel, profile))
    return sorted(leftovers)


def _member_leftover_line(rel: str, profile: str) -> str:
    """The report line for one leftover placed typed member."""
    return (
        f"{rel} carries the typed-member placement the starter "
        f"laid down for the {profile} profile, but the "
        "declaration renders no such file — the profile, or "
        "its placement for that member type, is no longer "
        "declared. Delete it by hand, or declare it again. "
        "Nothing was written."
    )


def _leftover_line(rel: str, profile: str | None) -> str:
    """The report line for one leftover surface."""
    if profile is not None:
        return (
            f"{rel} carries the frame the starter laid down for "
            f"the {profile} profile, but the declaration renders "
            "no such file — the profile, or that file in its "
            "declaration, is no longer declared. Delete it by "
            "hand, or declare it again. Nothing was written."
        )
    return (
        f"{rel} stands in the tree, but the declaration renders "
        "no such file — the route or profile that rendered it "
        "is no longer declared. It stays starter-owned by its "
        "path family: delete it by hand, or declare the route "
        "or profile that renders it. Nothing was written."
    )
