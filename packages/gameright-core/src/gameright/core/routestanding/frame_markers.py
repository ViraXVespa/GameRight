from __future__ import annotations
import re
from pathlib import Path
from ..found import _rel, _walk
from ..doclayout import relocate_rel, tree_path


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
    render, the Maintenance row, the profile addenda, and the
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
            or "protocol/maintenance.md`" in line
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
        maintenance = protocol_dir / "maintenance.md"
        charter = relocate_rel(root, "protocol/maintenance.md")
        if charter not in expected and maintenance.is_file():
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
