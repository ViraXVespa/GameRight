from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import reachability, scenarioprofile, statuspacket
from ..statuspacket import (
    CONFIG_REL,
    _iso,
)
from .badge import _badge_read_checkout, _badge_read_github, gauge_entry
from .checkout import _remote_head, _resolve_checkout, checkout_state


PROVENANCE = (
    "roadmap figures recomputed in this run from the "
    "read that produced the packet's roadmap sections; "
    "each repo's committed roadmap-badge.json read "
    "through the same transport in the same run (the "
    "GitHub contents API in github mode, the configured "
    "checkout in checkout mode) and compared on done "
    "and total; configured checkouts probed with git "
    "against the default branch's head read through "
    "`gh api` at {at}, the commits between counted by "
    "GitHub's compare"
)


def compute_section(
    gauges: list[dict], checkouts: list[dict], moment: datetime
) -> dict:
    """The packet's ``gauges`` section. Its state is
    ``diverged`` when any gauge diverges, ``partial``
    when nothing diverged but a board went unread,
    ``flagged`` when unmeasured gauges or named read
    paths stand and nothing diverged, and ``sound``
    otherwise — every gauge agreeing and every configured
    checkout current (or none configured)."""
    counts = {
        "agree": 0, "diverged": 0, "unmeasured": 0,
        "no_roadmap": 0, "unverified": 0,
        "checkouts_named": len(checkouts),
        "checkouts_flagged": 0,
    }
    for entry in gauges:
        verdict = entry["verdict"]
        key = "no_roadmap" if verdict == "no-roadmap" else verdict
        counts[key] += 1
    for entry in checkouts:
        if entry["state"] != "current":
            counts["checkouts_flagged"] += 1
    if counts["diverged"]:
        state = "diverged"
    elif counts["unverified"]:
        state = "partial"
    elif counts["unmeasured"] or counts["checkouts_flagged"]:
        state = "flagged"
    else:
        state = "sound"
    return {
        "state": state,
        "repos": gauges,
        "checkouts": checkouts,
        "counts": counts,
        "provenance": PROVENANCE.format(at=_iso(moment)),
    }


def section_for_packet(
    sections: list[dict],
    config: statuspacket.Config,
    watch: statuspacket.Watch,
    root: Path,
    moment: datetime,
    roadmap_failed: list[str] | tuple[str, ...] = (),
) -> dict:
    """The gauges section for one packet build: one badge
    read per repo whose packet read succeeded, through
    the transport that repo's roadmap was read through,
    and one state per configured checkout among the
    watched repos. A repo whose packet read failed, or
    whose roadmap read failed, is judged unverified —
    the check names the unknown, never a zero."""
    gauges: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if section.get("read") != "ok":
            gauges.append(
                {
                    "repo": repo,
                    "verdict": "unverified",
                    "problem": section.get("problem", ""),
                }
            )
            continue
        roadmap = section.get("roadmap")
        if roadmap is None:
            if repo in roadmap_failed:
                gauges.append(
                    {
                        "repo": repo,
                        "verdict": "unverified",
                        "problem": (
                            "the repo's roadmap read failed "
                            "in this run, so there is no "
                            "recomputed figure to gauge"
                        ),
                    }
                )
            else:
                gauges.append({"repo": repo, "verdict": "no-roadmap"})
            continue
        if watch.read_for(repo) == "github":
            badge, state, detail = _badge_read_github(repo)
        else:
            raw = config.checkouts.get(repo)
            if not raw:
                badge, state, detail = None, "failed", (
                    f"no local checkout is configured for "
                    f"{repo} in {CONFIG_REL} (checkouts:), "
                    "so its badge cannot be read from the "
                    "surface its roadmap was read from"
                )
            else:
                badge, state, detail = _badge_read_checkout(
                    _resolve_checkout(root, raw)
                )
        gauges.append(gauge_entry(repo, roadmap, badge, state, detail))
    checkouts: list[dict] = []
    remotes: dict[str, tuple[str | None, str | None, str]] = {}
    posture, _posture_problem = scenarioprofile.recorded_posture(root)
    for repo in watch.repos:
        raw = config.checkouts.get(repo)
        if raw is None and statuspacket.is_path_entry(repo):
            # A path entry's checkout is the path itself
            # (issue #944): its local gauges read there.
            raw = repo
        if raw is None:
            continue
        # The remote head is read only for a checkout that
        # can stand against it — a git checkout. A missing
        # or unversioned path is named from the filesystem
        # alone, and no GitHub call is spent on it. Under a
        # non-GitHub source-control posture (issue #944) no
        # GitHub read stands against the checkout at all:
        # the comparison reads unmeasured-by-posture, in
        # the same words as any unread remote.
        path = _resolve_checkout(root, raw)
        remote: tuple[str | None, str | None, str] = (None, None, "")
        if path.is_dir() and (path / ".git").exists():
            if posture.source_control != "github":
                remote = (None, None, (
                    "the tree's source-control posture is "
                    f"{posture.source_control} (recorded in "
                    "SETUP_NOTES.md), so no GitHub read stands "
                    "against the checkout"
                ))
            else:
                if repo not in remotes:
                    remotes[repo] = _remote_head(repo)
                remote = remotes[repo]
        checkouts.append(checkout_state(root, repo, raw, remote))
    return compute_section(gauges, checkouts, moment)
