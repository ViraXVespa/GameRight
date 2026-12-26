from __future__ import annotations
from pathlib import Path
from ..found import _rel, _walk
from .frame_markers import _MEMBER_MARKER, _SCAN_BYTES, _placement_profile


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
