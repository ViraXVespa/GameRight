from __future__ import annotations


def _display(repo: str) -> str:
    """A repo's display name: the name half of owner/name — the
    name her template prints (DepthDriver, WhatDwellsBelow,
    GameRight)."""
    return repo.rsplit("/", 1)[-1]


def _door_line(label: str, counts: dict) -> str:
    """One By Door line in the template's fields, from an
    axis entry (the packet's per-door counts, or its
    unaddressed remainder): Open, New, Closed, PRs Merged,
    PRs Open."""
    return (
        f"{label} - Open {counts['open_issues']} "
        f"- New {counts['new_issues']} "
        f"- Closed {counts['closed_issues']} "
        f"- PRs Merged {counts['merged_prs']} "
        f"- PRs Open {counts['open_prs']}"
    )


def _door_block(section: dict, name: str) -> list[str]:
    """A repo's By Door block (issue #1331): one line per
    door the packet's door axis carries for the repo, in
    the packet's order, then the axis's unaddressed line.
    A repo whose section carries no axis — its map was not
    read, and the packet's notes name why — prints its
    Unaddressed line alone, sourced from the section's own
    totals: every count the doors did not claim is the
    remainder, never a fabricated partition."""
    block = [f"-- {name} --"]
    axis = section.get("doors")
    if axis:
        for door, counts in (axis.get("counts") or {}).items():
            block.append(_door_line(door, counts))
        block.append(_door_line("Unaddressed", axis["unaddressed"]))
        return block
    issues = section["issues"]
    prs = section["prs"]
    block.append(_door_line("Unaddressed", {
        "open_issues": issues["remaining_open"],
        "new_issues": issues["new_count"],
        "closed_issues": issues["closed_count"],
        "merged_prs": prs["merged_count"],
        "open_prs": prs["open_count"],
    }))
    return block
