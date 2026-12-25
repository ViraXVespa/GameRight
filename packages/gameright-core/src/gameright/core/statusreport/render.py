from __future__ import annotations
from .. import (
    statusactive,
    statusclaims,
    statusgauges,
    statusmechanism,
    statuspacket,
    statustool,
)
from .doors import _display, _door_block


def _render(
    packet: dict,
    entries: list[tuple[str, str]],
    bullets: dict[str, list[str]],
    prior: dict[str, dict[str, int]],
    compose: bool = False,
) -> tuple[list[str], str]:
    """(report lines, problem): the template, field by field,
    every field sourced from the packet, the block, or the
    bullets — a field that cannot be sourced is the problem,
    named, and no line is rendered from a guess.

    ``compose`` is the Status Update flow's form (issue
    #961): the claims ledger renders by the composition rule
    — live collisions named, standing history counted, the
    enumeration left in the ledger's detailed output. The
    standing ``status report`` renders the ledger's full
    lines, as it always has."""
    clocks = packet.get("clocks") or {}
    deadline = clocks.get("deadline") or {}
    if deadline.get("state") != "live":
        if deadline.get("state") == "all-passed":
            past = deadline.get("nearest_past") or {}
            return [], (
                "the report's first line cannot be sourced: "
                "every deadline declared in design/status.yaml "
                f"has passed (the nearest, {past.get('name')}, "
                f"fell at {past.get('at')}). Declare the next "
                "deadline and run again — the packet itself was "
                "generated and stands"
            )
        return [], (
            "the report's first line cannot be sourced: no "
            "deadline is declared for this watch in "
            "design/status.yaml, so the packet carries no "
            "countdown. Declare one (deadlines: in the "
            "requester's profile, or at the top level) and run "
            "again — the packet itself was generated and stands"
        )
    since = clocks.get("since_last_report") or {}
    if since.get("state") != "measured":
        return [], (
            "the report's second line cannot be sourced: this "
            "run is the requester's baseline — no earlier "
            "watermark stands in design/status-watermarks.json, "
            "so there is no last report to measure from. The "
            "baseline now stands; the next report carries the "
            "clock"
        )
    lines = [
        f"Time Remaining Until Deadline: {deadline['remaining']}",
        f"Time Since Last Report: {since['elapsed']}",
    ]
    tool = packet.get("tool")
    if tool:
        # The producing tool names itself and its distance
        # from current (issue #566), in the packet section's
        # own sentence, so the report and the packet summary
        # say the same words. A packet built before the
        # section existed carries none, and no line is
        # printed for it here.
        lines.append(statustool.section_line(tool))
    lines += ["", "Active Work:"]
    for number, (name, work) in enumerate(entries, 1):
        lines.append(f"{number} - {name} - {work}")
    active = packet.get("active_work")
    if active:
        # The cross-check's verdicts ride in the packet; the
        # report prints them in the Active Work area — the
        # agreement stated, a mismatch named line by line
        # (issue #493). A packet built without the block's
        # entries (a plain packet run's) carries no section,
        # and nothing is printed for it here.
        lines.extend(statusactive.section_lines(active))
    mechanisms = packet.get("mechanisms")
    if mechanisms:
        # The mechanism gate's verdicts ride beside them
        # (issue #505): every next step standing on a live
        # mechanism stated, a defect or an unverified name
        # printed line by line in the same area.
        lines.extend(statusmechanism.section_lines(mechanisms))
    claims = packet.get("claims")
    if claims:
        # The claims ledger's verdicts ride beside them
        # (issue #508): every collision named with both
        # claimants, every lapse flagged, in the same area.
        # Under the flow's composition rule (issue #961) the
        # ledger renders composed instead: collisions named,
        # history counted.
        if compose:
            lines.extend(statusclaims.section_lines_composed(claims))
        else:
            lines.extend(statusclaims.section_lines(claims))
    gauges = packet.get("gauges")
    if gauges:
        # The gauges' verdicts ride beside them (issue
        # #511): every divergence named with both figures,
        # every configured read path named with its state,
        # in the same area.
        lines.extend(statusgauges.section_lines(gauges))
    lines += ["", "Completed Work:"]
    blocks: list[list[str]] = []
    door_blocks: list[list[str]] = []
    progress: list[str] = []
    for section in packet["repos"]:
        repo = section["repo"]
        name = _display(repo)
        if section.get("read") != "ok":
            return [], (
                f"{repo}'s Completed Work cannot be sourced: "
                f"its read failed ({section.get('problem', '')}), "
                "so its counts would be fabricated. The packet "
                "records the failure; fix the read and run again"
            )
        roadmap = section.get("roadmap")
        if roadmap is None:
            return [], (
                f"{repo} carries no roadmap section in the "
                "packet, so its Roadmap Progress and Progress "
                "lines cannot be sourced. The packet's notes "
                "name why the roadmap was not read"
            )
        window = section.get("window") or {}
        if window.get("baseline"):
            delta = 0
        elif repo in prior:
            delta = roadmap["percent"] - prior[repo]["percent"]
        else:
            return [], (
                f"{repo}'s Roadmap Progress cannot be sourced: "
                "no prior roadmap figure for it stands in "
                "design/status-watermarks.json — the state "
                "remembers figures only from runs of this build "
                "on — so the delta has no baseline. This run "
                "has recorded the current figure; the next "
                "report will carry the delta"
            )
        issues = section["issues"]
        prs = section["prs"]
        block = [
            f"-- {name} --",
            f"New Issue - {issues['new_count']}",
            f"Issues Closed - {issues['closed_count']}",
            f"Remaining Issues - {issues['remaining_open']}",
            f"PRs Merged - {prs['merged_count']}",
            f"Roadmap Progress - {delta}%",
        ]
        repo_bullets = bullets.get(name) or []
        if repo_bullets:
            block.append("~Notable Work~")
            block.extend(f"- {bullet}" for bullet in repo_bullets)
        blocks.append(block)
        door_blocks.append(_door_block(section, name))
        progress.append(
            f"{name} - {roadmap['percent']}% - {roadmap['done']} "
            f"of {roadmap['total']} items complete."
        )
    for i, block in enumerate(blocks):
        if i:
            lines.append("")
        lines.extend(block)
    lines += ["", "By Door:"]
    for i, block in enumerate(door_blocks):
        if i:
            lines.append("")
        lines.extend(block)
    lines += ["", "Progress:"]
    lines.extend(progress)
    return lines, ""
