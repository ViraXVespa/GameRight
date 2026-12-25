from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import reachability, scenarioprofile, statuspacket
from ..found import Found, _git, _root
from ..statuspacket import (
    CONFIG_REL,
    _iso,
)
from .section import section_for_packet
from .lines import section_lines


def run_gauges_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The
    inputs are validated exactly as the packet validates
    them — a config problem, an empty repo pool — and
    each refuses in plain words before any surface is
    read. Nothing is written and no watermark moves: the
    watermark file is not even opened. The run fails on
    a divergence or on a board it could not read; a
    named read path or an unmeasured gauge alone never
    fails it."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The check did not run."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, "", ""
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, "
                f"or name a pool in {CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    sections: list[dict] = []
    roadmap_failed: list[str] = []
    posture, _posture_problem = scenarioprofile.recorded_posture(root)
    posture_line = None
    if posture.source_control != "github":
        posture_line = (
            "posture: this tree's source-control posture is "
            f"{posture.source_control} (recorded in SETUP_NOTES.md), "
            "so the GitHub-derived gauges read unmeasured-by-posture "
            "and the checkout gauges read from the filesystem alone "
            "(issue #944)."
        )
    for repo in watch.repos:
        if posture.source_control != "github":
            sections.append({
                "repo": repo,
                "read": "posture",
                "problem": (
                    "the tree's source-control posture is "
                    f"{posture.source_control} (recorded in "
                    "SETUP_NOTES.md), so the repo's board is not "
                    "read from GitHub (issue #944)"
                ),
            })
            continue
        read_section, problem, issue_states = statuspacket._read_repo(
            repo, None
        )
        if problem:
            sections.append(
                {"repo": repo, "read": "failed", "problem": problem}
            )
            continue
        roadmap, _note, failed = statuspacket._roadmap_section(
            root, config, repo, moment.date(),
            watch.read_for(repo), issue_states,
        )
        entry = {"repo": repo, "read": "ok"}
        if roadmap is not None:
            entry["roadmap"] = roadmap
        if failed:
            roadmap_failed.append(repo)
        sections.append(entry)
    section = section_for_packet(
        sections, config, watch, root, moment, roadmap_failed
    )
    counts = section["counts"]
    lines = [
        f"gauges check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {counts['agree']} "
        "gauge(s) agreeing, "
        f"{counts['checkouts_named']} configured "
        "checkout(s) named)",
    ]
    if posture_line is not None:
        lines.insert(0, posture_line)
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS" if section["state"] in ("sound", "flagged") else "FAIL"
    )
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "state": section["state"],
        "diverged": counts["diverged"],
        "unmeasured": counts["unmeasured"],
        "checkouts_flagged": counts["checkouts_flagged"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def gauges_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status gauges-check``."""
    found, _section = run_gauges_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
