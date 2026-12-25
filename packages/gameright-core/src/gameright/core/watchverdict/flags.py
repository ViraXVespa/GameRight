from __future__ import annotations
from .constants import BEYOND_GROWTH_REMEDY, EVENT_KIND, EVENT_VERSION, FLAG_BASELINE_BEYOND_GROWTH, FLAG_RED_ON_RECONCILED, FLAG_TRANSITION
from .mergeable import _iso, mergeable_for
from .facts import reconciled_shas


def flag_event(state, entry, sha, flag, issue, source, now) -> dict | None:
    """A flag record — the watcher's one escalation
    shape, fired only for a valid issue. The record
    names the issue in plain words, never the state
    alone; a beyond-growth record also carries its
    clearing act as its remedy. Dedup is per (repo,
    pr, head, flag class): the same issue on the same
    head flags once; a new head carrying the same
    issue flags again."""
    repo, pr = entry["repo"], int(entry["pr"])
    key = f"{repo}|{pr}|{sha}|flag:{flag}"
    if key in state["fired"]:
        return None
    state["fired"].append(key)
    record = {
        "kind": EVENT_KIND,
        "version": EVENT_VERSION,
        "repo": repo,
        "pr": pr,
        "head_sha": sha,
        "verdict": "",
        "mergeable": mergeable_for(state, repo, pr, sha),
        "transition": FLAG_TRANSITION,
        "flag": flag,
        "issue": issue,
        "destination": entry["destination"],
        "source": source,
        "fired_at": _iso(now),
    }
    if flag == FLAG_BASELINE_BEYOND_GROWTH:
        # The record names its own clearing act: what a
        # desk does to clear this flag stands on the
        # record, not in the doctrine docs alone.
        record["remedy"] = BEYOND_GROWTH_REMEDY
    return record


def _red_on_reconciled(state, entry, sha, verdict, source, now) -> list[dict]:
    """Checks settling red on a head the reconciler
    produced flag as a valid issue beside the red
    event: the reconciliation's own tree failed, which
    no further automatic merge-in answers."""
    if verdict["verdict"] != "red":
        return []
    if sha not in reconciled_shas(state, entry["repo"], int(entry["pr"])):
        return []
    names = [
        fact.get("name", "") if isinstance(fact, dict) else str(fact)
        for fact in verdict["failing"]
    ]
    failing = ", ".join(name for name in names if name) or "unnamed checks"
    flag = flag_event(
        state, entry, sha, FLAG_RED_ON_RECONCILED,
        f"checks red on the reconciled tree: {failing}",
        source, now,
    )
    return [flag] if flag is not None else []
