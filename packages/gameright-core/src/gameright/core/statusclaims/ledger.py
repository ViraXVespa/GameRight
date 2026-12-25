from __future__ import annotations
import re
from datetime import datetime, timezone
from .. import statusactive, statuspacket
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts
from .grammar import LAPSE, parse_claim_record, parse_release_record


def _pr_activity(
    prs: list[dict], number: int
) -> list[tuple[int, datetime, datetime]]:
    """The open PRs referencing one issue, as (number,
    created, latest activity) triples: a PR references the
    issue when its title or body names ``#<number>`` (not
    followed by another digit — ``#5080`` is not ``#508``)."""
    needle = re.compile(r"#%d(?!\d)" % number)
    found: list[tuple[int, datetime, datetime]] = []
    for pr in prs:
        if not isinstance(pr, dict):
            continue
        text = f"{pr.get('title') or ''}\n{pr.get('body') or ''}"
        if not needle.search(text):
            continue
        created = _parse_ts(pr.get("createdAt"))
        if created is None:
            continue
        updated = _parse_ts(pr.get("updatedAt")) or created
        found.append((int(pr["number"]), created, max(created, updated)))
    found.sort(key=lambda triple: triple[0])
    return found


def issue_ledger(
    number: int,
    comments: object,
    prs: list[dict],
    moment: datetime,
) -> dict | None:
    """One open issue's ledger entry, or None when the issue
    carries no claim comments at all. ``comments`` is the
    issue's comment records as gh returns them (``body`` and
    ``createdAt``); ``prs`` is the repo's open PR records.

    Per agent, the latest claim block is the current record
    and the first block is the hold's *since* (supersession,
    as pinned in the module docstring). A claim's last
    activity is the latest of its own blocks, any later
    comment that is not another agent's claim block, and
    the activity of its referencing PRs opened at or after
    its first block. The claim is live while that activity
    stands within :data:`LAPSE` of the run instant, the
    boundary included. The agent's own well-formed release
    blocks split its blocks into holds (the release
    grammar, in the module docstring): the entry reports
    the latest hold, and a hold its release closed reads
    ``released`` whatever its activity says."""
    if not isinstance(comments, list):
        comments = []
    records: list[tuple[datetime, object]] = []
    for rec in comments:
        if not isinstance(rec, dict):
            continue
        instant = _parse_ts(rec.get("createdAt"))
        if instant is not None:
            records.append((instant, rec.get("body")))
    records.sort(key=lambda pair: pair[0])
    blocks: list[tuple[datetime, dict]] = []
    releases: list[tuple[datetime, dict]] = []
    malformed: list[dict] = []
    activity: list[datetime] = []
    for instant, body in records:
        if statusactive.sweep_marker(body) is not None:
            # The claims sweep's own comment (issue
            # #837): its act record — no claim, no
            # release, and never activity, or the
            # sweep's lapse note would revive the hold
            # it names as lapsed.
            continue
        parsed = parse_claim_record(body)
        if parsed is not None:
            if "malformed" in parsed:
                # A claim attempt that failed the grammar:
                # it stands on the issue as activity, and
                # the attempt is named, with its defect.
                activity.append(instant)
                malformed.append(
                    {
                        "at": _iso(instant),
                        "defect": parsed["malformed"],
                        "kind": "claim",
                    }
                )
            else:
                blocks.append((instant, parsed))
            continue
        released = parse_release_record(body)
        if released is None:
            # A plain comment: activity on the issue.
            activity.append(instant)
            continue
        # A release block stands on the issue as activity
        # like any other comment; a malformed one is also
        # named, with its defect, beside the claim attempts.
        activity.append(instant)
        if "malformed" in released:
            malformed.append(
                {
                    "at": _iso(instant),
                    "defect": released["malformed"],
                    "kind": "release",
                }
            )
        else:
            releases.append((instant, released))
    if not blocks and not malformed:
        return None
    referencing = _pr_activity(prs, number)
    by_agent: dict[str, list[tuple[datetime, dict]]] = {}
    for instant, parsed in blocks:
        by_agent.setdefault(parsed["agent"], []).append((instant, parsed))
    claims: list[dict] = []
    for agent, own in by_agent.items():
        # The agent's blocks split into holds at its own
        # releases: a release standing at or after the
        # blocks gathered so far closes that hold, and a
        # later block opens a new one. A release standing
        # before any block, or after the hold it would
        # close already closed, is inert. The entry
        # reports the latest hold.
        own_releases = sorted(
            at for at, rel in releases if rel["agent"] == agent
        )
        holds: list[tuple[list, datetime | None]] = []
        current: list[tuple[datetime, dict]] = []
        ri = 0
        for instant, parsed in own:
            while ri < len(own_releases) and own_releases[ri] < instant:
                if current:
                    holds.append((current, own_releases[ri]))
                    current = []
                ri += 1
            current.append((instant, parsed))
        while ri < len(own_releases):
            if current:
                holds.append((current, own_releases[ri]))
                current = []
            ri += 1
        if current:
            holds.append((current, None))
        hold, released_at = holds[-1]
        first_at, _first = hold[0]
        last_at, current_parsed = hold[-1]
        if released_at is not None:
            # The hold ended at its release: no later
            # activity revives it, and its last activity
            # is the release itself.
            claims.append(
                {
                    "agent": agent,
                    "row": current_parsed["row"],
                    "batch": current_parsed["batch"],
                    "door": current_parsed["door"],
                    "job": current_parsed.get("job", ""),
                    "exception": current_parsed.get("exception", ""),
                    "date": current_parsed["date"],
                    "since": _iso(first_at),
                    "claimed_at": _iso(last_at),
                    "last_activity": _iso(released_at),
                    "released_at": _iso(released_at),
                    "blocks": len(hold),
                    "superseded": len(hold) - 1,
                    "prs": [],
                    "state": "released",
                }
            )
            continue
        last_activity = last_at
        for instant in activity:
            if instant >= first_at:
                last_activity = max(last_activity, instant)
        own_prs: list[int] = []
        for pr_number, created, pr_active in referencing:
            if created >= first_at:
                own_prs.append(pr_number)
                last_activity = max(last_activity, pr_active)
        claims.append(
            {
                "agent": agent,
                "row": current_parsed["row"],
                "batch": current_parsed["batch"],
                "door": current_parsed["door"],
                "job": current_parsed.get("job", ""),
                "exception": current_parsed.get("exception", ""),
                "date": current_parsed["date"],
                "since": _iso(first_at),
                "claimed_at": _iso(last_at),
                "last_activity": _iso(last_activity),
                "released_at": "",
                "blocks": len(hold),
                "superseded": len(hold) - 1,
                "prs": own_prs,
                "state": (
                    "standing"
                    if moment - last_activity <= LAPSE
                    else "lapsed"
                ),
            }
        )
    claims.sort(key=lambda claim: claim["since"])
    live = [claim for claim in claims if claim["state"] == "standing"]
    if len(live) >= 2:
        verdict = "collision"
        for claim in live[1:]:
            claim["state"] = "colliding"
    elif live:
        verdict = "held"
    elif claims:
        verdict = (
            "lapsed"
            if any(claim["state"] == "lapsed" for claim in claims)
            else "released"
        )
    else:
        verdict = "malformed"
    return {
        "issue": number,
        "verdict": verdict,
        "claims": claims,
        "malformed": malformed,
    }
