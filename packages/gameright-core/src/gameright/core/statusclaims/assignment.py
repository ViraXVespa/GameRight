from __future__ import annotations
from datetime import datetime, timezone
from .. import statusactive, statuspacket
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts
from .grammar import LAPSE
from .ledger import _pr_activity


def issue_ledger_assignment(
    number: int,
    comments: object,
    assignees: object,
    journal_claims: list[dict],
    prs: list[dict],
    moment: datetime,
) -> dict | None:
    """One open issue's ledger entry under the assignment
    form, or None when the issue carries neither an
    assignment nor a derived hold. ``assignees`` is the
    issue's assignment field as gh returns it (a list of
    login records); ``journal_claims`` is this issue's
    standing claims from the journal leg's read, in the
    shape ``statusclaimjournal`` normalizes (agent, door,
    at, seq) — the journal's claim derivation (GR #1729):
    the claims that stand now, each effected by the
    journal event that triggered its work. There is no
    event history to fold: a released hold is absent,
    not closed, so this reader reports no released
    claims and no supersessions.

    A derived hold is **standing** while its last
    activity (the claim itself, any later non-machinery
    comment, its referencing PRs) stands within the
    lapse window — the assignment field corroborates
    but does not constitute the hold, so a hold stands
    on the derivation alone. (The derivation itself
    holds at most one claim per issue, so the collision
    verdict cannot arise from this source; the state
    stands in the vocabulary for the comment form.) A
    hold whose window closed is the claim-lapse residue:
    it reads **lapsed**, named by the derivation, never
    cleared by hand. An assignment standing with no
    derived hold at all is **unrecorded** (a hand-set
    assignee: held on the board, its holder unknown to
    the journal — the journal never effected a claim
    for it)."""
    if not isinstance(comments, list):
        comments = []
    activity: list[datetime] = []
    for rec in comments:
        if not isinstance(rec, dict):
            continue
        if statusactive.sweep_marker(rec.get("body")) is not None:
            continue
        instant = _parse_ts(rec.get("createdAt"))
        if instant is not None:
            activity.append(instant)
    referencing = _pr_activity(prs, number)
    assigned = bool(
        isinstance(assignees, list)
        and any(
            isinstance(a, dict) and a.get("login")
            for a in assignees
        )
    )
    claims: list[dict] = []
    for claim_in in sorted(journal_claims, key=lambda e: e["seq"]):
        claimed_at = claim_in["at"]
        last_activity = claimed_at
        for instant in activity:
            if instant >= claimed_at:
                last_activity = max(last_activity, instant)
        own_prs: list[int] = []
        for pr_number, created, pr_active in referencing:
            if created >= claimed_at:
                own_prs.append(pr_number)
                last_activity = max(last_activity, pr_active)
        claims.append(
            {
                "agent": claim_in["agent"],
                "row": "",
                "batch": "",
                "door": claim_in["door"],
                "date": claimed_at.date().isoformat(),
                "since": _iso(claimed_at),
                "claimed_at": _iso(claimed_at),
                "blocks": 1,
                "superseded": 0,
                "prs": own_prs,
                "last_activity": _iso(last_activity),
                "released_at": "",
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
        verdict = "lapsed"
    elif assigned:
        # No derived hold names this assignment: a
        # hand-set assignee outside the protocol — held
        # on the board, its holder unrecorded, because
        # the journal never effected a claim for it.
        last = max(activity) if activity else None
        claims = [
            {
                "agent": "",
                "row": "",
                "batch": "",
                "door": "",
                "date": "",
                "since": "",
                "claimed_at": "",
                "last_activity": _iso(last) if last else "",
                "released_at": "",
                "blocks": 0,
                "superseded": 0,
                "prs": [],
                "state": "unrecorded",
            }
        ]
        verdict = "held"
    else:
        return None
    entry: dict = {
        "issue": number,
        "verdict": verdict,
        "claims": claims,
        "malformed": [],
    }
    if assigned and claims and all(
        claim["state"] == "lapsed" for claim in claims
    ):
        # The assignment outlives the hold it carried:
        # a fossil on the board's face, the sweep's to
        # clear — the derivation names it, the sweep's
        # act is the clearing.
        entry["assignment_fossil"] = True
    return entry
