from __future__ import annotations
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    parse_routes,
)
from .citations import _citations, _derived_status, _stands_ahead
from .roadmapparse import _parse_roadmap_subset


def roadmap_item_states(
    text: str,
    issue_states: dict[int, str] | None = None,
) -> tuple[dict | None, str]:
    """(read, problem): the per-item derivation read over one
    roadmap source — the cured reader's derivation (#260, #757,
    #1276) stated per item instead of folded into a summary's
    counts, for a consumer that must name the items themselves
    (the roadmap-currency check, issue #1293).

    The read mirrors ``roadmap_summary``'s derivation exactly —
    the same parse (``_parse_roadmap_subset``), the same citation
    collection (``_citations``), the same board rule
    (``_derived_status``) and the same ahead discipline
    (``_stands_ahead``) — so a divergence this read names is the
    divergence the packet's own derivation would name, never a
    second opinion. Each item's record carries its ``id``,
    ``title`` and group, its ``stored`` status, the board's
    derived status as ``board`` (None when the item cites
    nothing — there is nothing to derive), whether it stands
    ahead on its ``ahead:`` stated evidence, the state the
    surfaces carry as ``carried`` (the stored status for an
    ahead item, the board's derivation otherwise), and its
    ``citations``.

    The derivation degrades whole, as the summary's does: when
    no board read stands behind the read (``issue_states`` is
    None) or the read cannot cover a cited issue, the read
    stands ``live: False`` with the reason named and no item
    carries a derived state — a partial read is no read. A
    roadmap citing no issues is live by construction."""
    parsed, problem = _parse_roadmap_subset(text.split("\n"))
    if problem:
        return None, problem
    items = parsed["items"]
    mode = "pillars" if parsed["mode"] == "pillars" else "milestones"
    group_key = "pillar" if mode == "pillars" else "milestone"
    cited = [(it, _citations(it)) for it in items]
    cited = [(it, nums) for it, nums in cited if nums]

    live = True
    reason = ""
    if cited and issue_states is None:
        live = False
        reason = (
            "no board read stands behind the read — the item "
            "states are the source's stored statuses, underived"
        )
    elif cited:
        missing = [
            (it, [n for n in nums if n not in issue_states])
            for it, nums in cited
        ]
        missing = [(it, nums) for it, nums in missing if nums]
        if missing:
            names = ", ".join(
                f"item {it['id']} (issue "
                f"{', '.join(str(n) for n in nums)})"
                for it, nums in missing
            )
            live = False
            reason = (
                f"the issue(s) cited by {names} could not be "
                "read in the board read — a partial read is "
                "no read"
            )

    records: list[dict] = []
    cited_by_item = {id(it): nums for it, nums in cited}
    for it in items:
        nums = cited_by_item.get(id(it), [])
        board = None
        ahead = False
        if live and nums:
            board = _derived_status([issue_states[n] for n in nums])
            ahead = _stands_ahead(it, board)
        carried = it["status"] if (board is None or ahead) else board
        records.append({
            "id": it["id"], "title": it["title"],
            "group": it[group_key], "stored": it["status"],
            "board": board, "ahead": ahead, "carried": carried,
            "citations": nums,
        })
    return {"live": live, "reason": reason, "items": records}, ""


def _checkout_provenance(checkout: Path) -> dict:
    """Where the roadmap file being read actually stands, so a
    stale copy wired into ``checkouts:`` is visible in the packet
    itself instead of reporting old progress under a clean PASS
    (issue #171).

    A plain folder (no ``.git``) is honestly ``versioned: False``
    — the section still works, the signal just says what it is.
    A git checkout reports its HEAD short sha, its branch (None
    when HEAD is detached), and ``roadmap_dirty``: whether
    design/roadmap.yaml itself carries uncommitted changes. The
    dirty scope is the roadmap file, not the whole tree — the
    packet reads exactly that file, so unrelated work in progress
    elsewhere in the tree does not make its numbers stale, and a
    dirty roadmap file is precisely the copy whose numbers may
    not match any commit. A failed probe degrades its field to
    None (unknown), never fails the section."""
    if not (checkout / ".git").exists():
        return {"versioned": False}
    code, out, _err = _git(checkout, "rev-parse", "--short", "HEAD", timeout=30)
    head = out if code == 0 else None
    if head is None:
        return {
            "versioned": True, "head": None, "branch": None,
            "roadmap_dirty": None,
        }
    code, out, _err = _git(
        checkout, "symbolic-ref", "--short", "-q", "HEAD", timeout=30
    )
    branch = out if code == 0 else None
    code, out, _err = _git(
        checkout, "status", "--porcelain", "--", "design/roadmap.yaml",
        timeout=30,
    )
    status = out if code == 0 else None
    return {
        "versioned": True,
        "head": head.strip(),
        "branch": branch.strip() if branch and branch.strip() else None,
        "roadmap_dirty": None if status is None else bool(status.strip()),
    }
