"""The receipts draft's text half (issue #677): the
check-runs denomination and the skeleton's lines —
pure over the reads they are handed.

The denomination keeps, per check name, the runs
standing at that name's latest ``started_at`` — every
run in the newest cluster, so duplicate names across
workflow families at one start second are each read —
and counts them success / skipped / failed /
outstanding (skipped carries neutral, the watch
verdict's green set beside success).

The skeleton's lines are shaped so the draft passes
``receipts-check`` by construction, not by luck:
every window merge is named in PR form in its own
block, and no line carries merge vocabulary without
its number — the slot lines and the framing carry
none at all, so the check's parse finds no unnamed
claim in an unfilled skeleton.
"""
from __future__ import annotations

from datetime import datetime

from .statuspacket import _iso, _parse_ts
from .watchverdict import GREEN_CONCLUSIONS

SLOT = "outcome: [the desk's line — the draft writes none]"


def denominate_checks(payload: object) -> dict | None:
    """The counts over one check-runs read (the
    ``get_check_runs`` payload shape: a mapping with a
    ``check_runs`` list), or None when the payload is
    not that shape. ``runs`` is every run the read
    carried, kept and superseded alike; ``checks`` is
    the kept runs, counted by state, with the failing
    runs' names in ``failing``."""
    if not isinstance(payload, dict):
        return None
    runs = payload.get("check_runs")
    if not isinstance(runs, list):
        return None
    facts = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        facts.append(
            {
                "name": str(run.get("name") or ""),
                "status": str(run.get("status") or ""),
                "conclusion": run.get("conclusion"),
                "started": _parse_ts(run.get("started_at")),
            }
        )
    latest: dict[str, datetime | None] = {}
    for fact in facts:
        name = fact["name"]
        if name not in latest or (
            fact["started"] is not None
            and (latest[name] is None or fact["started"] > latest[name])
        ):
            latest[name] = fact["started"]
    kept = [
        fact for fact in facts if fact["started"] == latest[fact["name"]]
    ]
    counts = {
        "runs": len(facts),
        "checks": len(kept),
        "success": 0,
        "skipped": 0,
        "failed": 0,
        "outstanding": 0,
        "failing": [],
    }
    for fact in kept:
        if fact["status"] != "completed":
            counts["outstanding"] += 1
        elif fact["conclusion"] == "success":
            counts["success"] += 1
        elif fact["conclusion"] in GREEN_CONCLUSIONS:
            counts["skipped"] += 1
        else:
            counts["failed"] += 1
            counts["failing"].append(fact["name"])
    counts["failing"].sort()
    return counts


def _block_lines(block: dict) -> list[str]:
    heading = f"PR #{block['number']}"
    if block["title"]:
        heading += f" — {block['title']}"
    facts = []
    if block["merge_sha"]:
        facts.append(f"merge commit `{block['merge_sha']}`")
    else:
        facts.append("merge commit not recorded on the board")
    if block["merged_at"] is not None:
        facts.append(f"at {_iso(block['merged_at'])}")
    if block["linked_problem"]:
        facts.append(
            f"linked issue: not read — {block['linked_problem']}"
        )
    elif block["linked"]:
        facts.append(
            ", ".join(
                f"linked issue #{issue['number']} "
                f"({issue['state'] or 'state not read'})"
                for issue in block["linked"]
            )
        )
    else:
        facts.append("no linked issue on the board's record")
    if block["branch"]:
        standing = "deleted" if block["branch_deleted"] else "standing"
        facts.append(f"branch {block['branch']} {standing}")
    else:
        facts.append("head branch not recorded on the board")
    lines = [heading, "; ".join(facts)]
    if block["checks"] is not None:
        counts = block["checks"]
        checks_line = (
            f"checks at the final head `{block['head_sha']}`: "
            f"{counts['checks']} checks from {counts['runs']} "
            f"runs — {counts['success']} success, "
            f"{counts['skipped']} skipped, {counts['failed']} "
            f"failed, {counts['outstanding']} outstanding"
        )
        if counts["failing"]:
            checks_line += "; failing: " + ", ".join(counts["failing"])
        lines.append(checks_line)
    else:
        lines.append(
            "checks at the final head: not read — "
            f"{block['checks_problem']}"
        )
    lines.append(SLOT)
    return lines


def draft_lines(draft: dict) -> list[str]:
    """The skeleton as printed lines: the framing (the
    window, the provenance), one section per repo, one
    block per landing — the mechanical fields filled,
    the outcome lines standing as slots. The text is
    the batch the desk then writes its gloss into."""
    window = draft["window"]
    lines = [
        "Receipts draft — the mechanical skeleton for the "
        f"window {window['since']} .. {window['until']}: "
        "one block per landing, its fields filled from "
        "the board; the outcome slots are the desk's to "
        "write — the draft states no outcome of its own.",
        f"provenance: {draft['provenance']}.",
    ]
    for entry in draft["repos"]:
        lines += ["", f"## {entry['repo']}"]
        if not entry["blocks"]:
            lines.append("no landings in the window on this board.")
        for block in entry["blocks"]:
            lines.append("")
            lines.extend(_block_lines(block))
    return lines
