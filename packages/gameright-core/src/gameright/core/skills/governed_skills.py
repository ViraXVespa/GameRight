from __future__ import annotations


# The governed instruction surfaces (issue #944, from the
# census on that issue): the shipped skills whose steps
# direct source-control or GitHub acts, and what stands
# down. The instruction text stays canonical — the
# posture is applied here, at the serving surface, as a
# heading over the served text, so a stood-down act is
# never directed under a posture that disables it.
# kind "github": the named acts do not run under
# local-git or none. kind "git": the named act does not
# run under none.
GOVERNED_SKILLS: dict[str, tuple[str, str]] = {
    "verify-and-merge": (
        "github",
        "the merge-and-verify cycle it directs — the pull "
        "request it opens, reads and merges on GitHub",
    ),
    "scope-work-item": (
        "github",
        "its board step — the issue it reads and claims "
        "on GitHub",
    ),
    "write-changelog-entry": (
        "git",
        "its landing step — `doc changelog land`, which "
        "reads the chain through git",
    ),
}


# The packs governed through a member (issue #944): the
# heading names the member whose acts stand down.
GOVERNED_PACKS: dict[str, str] = {
    "landing": "verify-and-merge",
    "full-flow": "verify-and-merge",
}


def posture_heading(name: str, root) -> list[str]:
    """The stand-down heading for one governed skill
    served whole from a tree at ``root`` (issue #944):
    the lines to print ahead of the skill's text, or an
    empty list when the tree's posture leaves the skill's
    acts standing (or the skill is not governed)."""
    from .. import scenarioprofile

    entry = GOVERNED_SKILLS.get(name)
    if entry is None:
        return []
    kind, what = entry
    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return []
    down = (
        posture.source_control != "github"
        if kind == "github"
        else posture.source_control == "none"
    )
    if not down:
        return []
    return [
        f"posture notice (issue #944): this tree's source-control "
        f"posture is {posture.source_control} (recorded in "
        f"SETUP_NOTES.md), and under it {what} does not run — "
        "that part of the skill below stands down by name. The "
        "rest of the skill stands as written.",
        "",
    ]
