"""``gameright status report``: Vira's status report, rendered.

One command stands where a hand assembly used to (issue #475).
It generates the status packet through the packet's own code
path — the watermarks advance exactly once, exactly as a packet
run's do — and renders her fixed template (the format's home is
the coordination tree's ``status-report-format.md``; this module
reproduces its shape) from three inputs only: the fresh packet,
the driver checkpoint's machine-lifted Active Work block, and
the one hand-written input, a bullets file naming each repo's
notable work for the period.

Every field is sourced, or the render refuses in plain words.
The checkpoint block is **lifted, never scraped**: only the
lines under its heading are read, in the shape the driver
writes them (``- <Repo> - <work>``), and a block that is absent,
empty or malformed stops the render before the packet is
generated, so a typo in an input never consumes a delta window.
The bullets file is per-repo sections (``## <Repo>`` over
``- <bullet>`` lines); a repo with no section renders no
bullets, the template's own rule. What only the run itself can
decide is refused after generation, and says so: a repo whose
read failed, a repo carrying no roadmap section, a clock the
packet could only name as absent, and a Roadmap Progress delta
whose prior figure was never recorded — that last refusal is
self-healing, because the run that hits it records the current
figure, and the next report carries the delta.

The block itself is cross-checked against the boards the
packet read (issue #493, ``gameright.core.statusactive``):
every stream the block names must have live work — an open
PR, or an open issue carrying a live §3 claim — and every
stream with live work must be named. The verdicts are
structured into the packet's ``active_work`` section, and
any mismatch prints as plain-words lines in the rendered
Active Work area; the render stands either way, because the
report is the surface the finding belongs on. The standalone
gate is ``gameright status active-check``.

The checkpoint's next steps are gated the same way (issue
#505, ``gameright.core.statusmechanism``): every mechanism a
step names is resolved against its substrate — the boards,
or the substrate command the config declares for its kind —
and the verdicts are structured into the packet's
``mechanisms`` section, their plain-words lines printed in
the same Active Work area. A mechanism-less step is a
defect (R6), and a named mechanism the check cannot verify
is printed as unverified, never carried as standing. The
standalone gate is ``gameright status mechanism-check``.

The boards' claims are ledgered the same way (issue #508,
``gameright.core.statusclaims``): every contributor-
protocol §3 claim on the watched boards is parsed in the
full grammar and judged — who holds what, since when,
lapse computed over the protocol's 2 hours — and the
verdicts are structured into the packet's ``claims``
section, their plain-words lines printed in the same
Active Work area. No issue may stand under two live
claims: a collision is printed there, with both claimants;
a lapsed claim is flagged, never a failure. The standalone
gate is ``gameright status claims-check``.

The roadmap gauges are cross-checked the same way (issue
#511, ``gameright.core.statusgauges``): each repo's
committed badge is read through the same transport in the
same run and compared against the packet's recomputed
figures, and every configured checkout's state is measured
and named — the verdicts are structured into the packet's
``gauges`` section, their plain-words lines printed in the
same Active Work area. A divergence is printed there, with
both figures; a named read path or an unmeasured gauge is
a flag, never a failure. The standalone gate is
``gameright status gauges-check``.

The By Door section renders from the packet's door axis
(issue #1228's build, consumed by issue #1331's): one line
per door the axis carries for a repo, in the packet's
order, in the template's fields, then the axis's
unaddressed line. A repo whose section carries no axis —
its map was not read, and the packet's notes name why —
prints its Unaddressed line alone, sourced from the
section's own totals.

MCP classification (see ``gameright.core.mcp.ACCESS``): a report
run is a **write** — it generates the packet, which writes the
packet file and moves the requester's watermarks.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from . import (
    statusactive,
    statusclaims,
    statusgauges,
    statusmechanism,
    statuspacket,
    statustool,
)
from .found import Found, _root

_HEADING_PREFIX = "## Active Work (machine-lifted"
_ENTRY_RE = re.compile(r"^- (\S+) (?:—|-) (.+)$")


def _display(repo: str) -> str:
    """A repo's display name: the name half of owner/name — the
    name her template prints (DepthDriver, WhatDwellsBelow,
    GameRight)."""
    return repo.rsplit("/", 1)[-1]


def _resolve(root: Path, raw: str) -> Path:
    """A configured path as the packet resolves its checkouts:
    ``~`` expanded, a relative path standing on the root."""
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def parse_active_work(text: str) -> tuple[list[tuple[str, str]], str]:
    """(entries, problem) for the checkpoint's machine-lifted
    Active Work block: the lines under the ``## Active Work
    (machine-lifted ...`` heading, up to the next heading, each
    ``- <Repo> - <work>`` (an em dash may stand for the second
    separator). Nothing outside the block is read — the
    checkpoint's prose is the driver's, and scraping it would
    make the report stand on sentences nobody wrote for it."""
    lines = text.splitlines()
    start = None
    for i, raw in enumerate(lines):
        if raw.strip().startswith(_HEADING_PREFIX):
            start = i
            break
    if start is None:
        return [], (
            "the checkpoint carries no Active Work block: no line "
            f"begins {_HEADING_PREFIX!r}. The block is the report's "
            "only source for Active Work — the driver writes it "
            "in the agreed shape, and the report never scrapes "
            "the checkpoint's prose instead"
        )
    entries: list[tuple[str, str]] = []
    for raw in lines[start + 1:]:
        stripped = raw.strip()
        if stripped.startswith("#"):
            break
        if not stripped:
            continue
        match = _ENTRY_RE.match(stripped)
        if match is None:
            return [], (
                "the checkpoint's Active Work block carries a "
                f"line that is not an entry: {stripped!r}. An "
                "entry is '- <Repo> - <the work being done>'"
            )
        entries.append((match.group(1), match.group(2).strip()))
    if not entries:
        return [], (
            "the checkpoint's Active Work block names no entries: "
            "it stands empty, and a report with an empty Active "
            "Work section would say the house is idle when it "
            "may only be unrecorded"
        )
    return entries, ""


def parse_bullets(
    text: str, known: set[str]
) -> tuple[dict[str, list[str]], str]:
    """(bullets, problem) for the bullets file: ``## <Repo>``
    sections over ``- <bullet>`` lines, keyed by display name.
    A ``# `` title line is the file's own and is passed over;
    anything else that is not a section or a bullet is a problem
    in plain words — the file is the report's one hand-written
    input, so a typo in it is named, never silently dropped."""
    bullets: dict[str, list[str]] = {}
    current: str | None = None
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("## "):
            current = stripped[3:].strip()
            if current not in known:
                return {}, (
                    f"the bullets file names a section for "
                    f"{current!r}, which is not one of the "
                    f"watched repos ({', '.join(sorted(known))}); "
                    "a heading is '## <Repo>' with the repo's "
                    "display name"
                )
            bullets.setdefault(current, [])
            continue
        if stripped.startswith("# "):
            continue
        if stripped.startswith("#"):
            return {}, (
                f"the bullets file carries a heading that is "
                f"not a repo section: {stripped!r}. A section "
                "heading is '## <Repo>'"
            )
        if current is None:
            return {}, (
                f"the bullets file carries a line before any "
                f"repo section: {stripped!r}. Bullets live under "
                "a '## <Repo>' heading"
            )
        if not stripped.startswith("- "):
            return {}, (
                f"the bullets file's {current} section carries "
                f"a line that is not a bullet: {stripped!r}. A "
                "bullet is '- <the notable work>'"
            )
        bullets[current].append(stripped[2:].strip())
    return bullets, ""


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


def _refusal(
    requester: str, error: str, line: str
) -> tuple[Found, None]:
    return Found(
        lines=[line], status="FAIL",
        fields={"requester": requester, "error": error},
    ), None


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


def build_report(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    mode_override: str = "",
    read_override: str = "",
    now: datetime | None = None,
) -> tuple[Found, str | None]:
    """Build one report over the resolved watch. Returns
    (Found, report text) — the text is None when the run refused.

    The input files are validated before the packet is
    generated, so a broken checkpoint or bullets file never
    consumes a delta window; the state the render measures from
    (the roadmap memory) is read before generation, because
    generation advances it."""
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            requester, "bad-config",
            "\n".join(problems + ["Nothing was written."]),
        )
    _marks, memory, problem = statuspacket.load_state(root)
    if problem:
        return _refusal(requester, "bad-state", problem)
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, mode_override, read_override
    )
    if not watch.checkpoint:
        return _refusal(
            requester, "no-checkpoint",
            "no checkpoint is configured for this watch: "
            "status report lifts Active Work from the driver "
            "checkpoint's machine-lifted block, and no path is "
            "named. Declare checkpoint: in design/status.yaml "
            "(the requester's profile, or the top level). "
            "Nothing was written.",
        )
    checkpoint_path = _resolve(root, watch.checkpoint)
    if not checkpoint_path.is_file():
        return _refusal(
            requester, "checkpoint-missing",
            f"the configured checkpoint {checkpoint_path} is "
            "not a file. Nothing was written.",
        )
    try:
        checkpoint_text = checkpoint_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _refusal(
            requester, "checkpoint-missing",
            f"the configured checkpoint {checkpoint_path} "
            "cannot be read as UTF-8 text. Nothing was written.",
        )
    entries, problem = parse_active_work(checkpoint_text)
    if problem:
        return _refusal(
            requester, "bad-checkpoint",
            problem.rstrip(".") + ". Nothing was written.",
        )
    # The mechanism gate's input (issue #505): the same
    # checkpoint's next-step lines, parsed here — the parse
    # never refuses, because a checkpoint naming no step
    # lines is the gate's own named state (no-steps), stated
    # in the packet and the report, not a broken input.
    steps = statusmechanism.parse_next_steps(checkpoint_text)
    bullets: dict[str, list[str]] = {}
    if watch.bullets:
        bullets_path = _resolve(root, watch.bullets)
        if bullets_path.is_file():
            try:
                bullets_text = bullets_path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                return _refusal(
                    requester, "bad-bullets",
                    f"the configured bullets file {bullets_path} "
                    "cannot be read as UTF-8 text. Nothing was "
                    "written.",
                )
            bullets, problem = parse_bullets(
                bullets_text, {_display(repo) for repo in watch.repos}
            )
            if problem:
                return _refusal(
                    requester, "bad-bullets",
                    problem.rstrip(".") + ". Nothing was written.",
                )
    prior = memory.get(watch.requester, {})
    found, packet = statuspacket.build_packet(
        root,
        requester=requester,
        repos_override=repos_override,
        mode_override=mode_override,
        read_override=read_override,
        now=now,
        active_work=entries,
        next_steps=steps,
        claims_ledger=True,
        gauges=True,
    )
    if packet is None or found.status == "FAIL":
        return found, None
    lines, problem = _render(packet, entries, bullets, prior)
    if problem:
        return _refusal(requester, "unsourced-field", problem)
    text = "\n".join(lines) + "\n"
    fields = {
        "requester": watch.requester,
        "repos": len(packet["repos"]),
        "active": len(entries),
        "packet": found.fields.get("packet", ""),
    }
    active = packet.get("active_work")
    if active:
        # The render stands — the mismatch is printed on it,
        # in the Active Work area — and the run's fields carry
        # the check's state so a caller can gate on it without
        # reading the text.
        fields["active_check"] = active["state"]
        fields["active_problems"] = sum(
            1
            for stream in active["streams"]
            if stream["verdict"] in (
                "named-not-live", "live-not-named", "named-not-watched",
            )
        )
    mechanisms = packet.get("mechanisms")
    if mechanisms:
        # The same carriage for the mechanism gate (issue
        # #505): the render stands, the verdicts print on it,
        # and the fields carry its state and defect count.
        fields["mechanism_check"] = mechanisms["state"]
        fields["mechanism_problems"] = sum(
            1
            for step in mechanisms["steps"]
            if step["verdict"] in ("dead", "bare")
        )
    claims = packet.get("claims")
    if claims:
        # The same carriage for the claims ledger (issue
        # #508): the render stands, the verdicts print on
        # it, and the fields carry its state and its
        # collision, lapse and release counts.
        fields["claims_check"] = claims["state"]
        fields["claims_collisions"] = claims["counts"]["collisions"]
        fields["claims_lapsed"] = claims["counts"]["lapsed"]
        fields["claims_released"] = claims["counts"]["released"]
    gauges = packet.get("gauges")
    if gauges:
        # The same carriage for the gauges (issue #511):
        # the render stands, the verdicts print on it, and
        # the fields carry its state and its divergence
        # and unmeasured counts.
        fields["gauges_check"] = gauges["state"]
        fields["gauges_diverged"] = gauges["counts"]["diverged"]
        fields["gauges_unmeasured"] = gauges["counts"]["unmeasured"]
    return Found(lines=lines, status="PASS", fields=fields), text


def report(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status report``."""
    found, _text = build_report(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
        mode_override=str(getattr(ctx.args, "mode", "") or ""),
        read_override=str(getattr(ctx.args, "read", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
