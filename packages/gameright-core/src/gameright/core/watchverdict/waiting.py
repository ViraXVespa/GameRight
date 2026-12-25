from __future__ import annotations
from .constants import EVENT_KIND, EVENT_VERSION, STALE_COURSE, STALE_COURSE_REMEDY, STALE_COURSE_TITLE, WAITING_CONFLICTED, WAITING_CONFLICTED_REMEDY, WAITING_CONFLICTED_TITLE
from .mergeable import _iso, mergeable_for
from .facts import reconciled_shas, stale_course_for


def _stale_course_transition(state, entry, sha, source, now) -> list[dict]:
    """The named transition — "red, staleness alone:
    main moved" — as its own event record, or nothing
    (issue #1929). It fires when two facts stand
    together for a head: the red verdict stands fired
    for it, and a speciation read recorded for the
    head names every failing check as the staleness
    class, each speciated from its own lines. Unlike
    the green-unmergeable pair, the read completes the
    condition on its own, so the read's door (``watch
    reconcile-course``) is the trigger — no settle path
    fires it, because no delivery carries the
    speciation. A head the reconciler produced is
    excluded: its red flags as red-on-reconciled beside
    the verdict, and the act never answers its own
    product. Dedup is per (repo, pr, head, condition):
    a re-read at the same head fires nothing; a new
    head is a new condition and is speciated afresh.
    The event names each failing check and the species
    its lines carried — surface and trigger only: the
    cure is the reconcile act's in its course form,
    never the watcher's."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    if f"{repo}|{pr}|{sha}|red" not in state["fired"]:
        return []
    failing = stale_course_for(state, repo, pr, sha)
    if not failing:
        return []
    if sha in reconciled_shas(state, repo, pr):
        return []
    key = f"{repo}|{pr}|{sha}|{STALE_COURSE}"
    if key in state["fired"]:
        return []
    state["fired"].append(key)
    return [
        {
            "kind": EVENT_KIND,
            "version": EVENT_VERSION,
            "repo": repo,
            "pr": pr,
            "head_sha": sha,
            "verdict": "red",
            "mergeable": mergeable_for(state, repo, pr, sha),
            "transition": STALE_COURSE,
            "title": STALE_COURSE_TITLE,
            "remedy": STALE_COURSE_REMEDY,
            "failing": failing,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def _waiting_conflicted_transition(state, entry, sha, source, now, active=None) -> list[dict]:
    """The named transition — "waiting, conflicted: main
    moved" — as its own event record, or nothing (issue
    #1576). It fires when a mergeable read stands
    recorded for a head as ``conflicting``, check
    activity stands for the head, and no verdict stands
    fired for it: the PR is still waiting on its checks,
    so the green-unmergeable pair (which needs the
    green) cannot fire and no settled event wakes the
    holder — until this condition, the state derived
    nothing at all. The judgement stands at the
    watcher's read doors — a mergeable fact delivered
    or read for a head found waiting — never on the
    per-delivery settle path: a head mid-settle is
    spoken for by its verdict alone, and a fact that
    arrives ahead of the head's checks (the recorded
    sequences' own order) fires nothing until a read
    finds the head waiting. The activity requirement is
    the waiting itself: a head with no check activity
    standing is not yet waiting (its checks may have
    settled outside the watcher's record, where the
    verdict family speaks when its read arrives).
    ``active`` is the caller's word for activity the
    state cannot see — the reconcile read's own runs;
    None derives it from the state's recorded runs and
    suites. No verdict is required and none is implied,
    and once a verdict fires for the head the verdict
    family owns it (a green landing while the head
    still stands conflicting fires green-unmergeable as
    it always has). Dedup is per (repo, pr, head,
    condition): a re-read at the same head fires
    nothing; a new head is a new condition. The
    transition is the reconciler's trigger (``watch
    reconcile-act``) in its waiting form: the routine
    mechanical case is repaired by the system, and a
    conflict that is not mechanical flags to the holder
    through the act."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    if mergeable_for(state, repo, pr, sha) != "conflicting":
        return []
    if active is None:
        active = any(
            fact.get("repo") == repo and fact.get("sha") == sha
            for fact in list(state["runs"].values()) + list(state["suites"].values())
        )
    if not active:
        return []
    if f"{repo}|{pr}|{sha}|green" in state["fired"]:
        return []
    if f"{repo}|{pr}|{sha}|red" in state["fired"]:
        return []
    key = f"{repo}|{pr}|{sha}|{WAITING_CONFLICTED}"
    if key in state["fired"]:
        return []
    state["fired"].append(key)
    return [
        {
            "kind": EVENT_KIND,
            "version": EVENT_VERSION,
            "repo": repo,
            "pr": pr,
            "head_sha": sha,
            "verdict": "",
            "mergeable": "conflicting",
            "transition": WAITING_CONFLICTED,
            "title": WAITING_CONFLICTED_TITLE,
            "remedy": WAITING_CONFLICTED_REMEDY,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]
