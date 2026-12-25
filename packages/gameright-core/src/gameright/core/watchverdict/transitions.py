from __future__ import annotations
from .constants import EVENT_KIND, EVENT_VERSION, GENERATED_CHECK_NAME, GENERATED_STALE, GENERATED_STALE_REMEDY, GENERATED_STALE_TITLE, LABEL_STALE, LABEL_STALE_REMEDY, LABEL_STALE_TITLE, UNMERGEABLE, UNMERGEABLE_REMEDY, UNMERGEABLE_TITLE
from .mergeable import _iso, mergeable_for
from .facts import base_fact_for, label_stale_for, reconciled_shas


def _unmergeable_transition(state, entry, sha, source, now) -> list[dict]:
    """The named transition — "green, unmergeable: main
    moved" — as its own event record, or nothing. It
    fires when the green verdict stands fired for this
    head and the mergeable fact at this head is
    ``conflicting``, whichever of the two landed second:
    the settle that completes the pair fires it. Dedup
    is per (repo, pr, head, condition): the transition
    fires at most once for a head, so a conflicting fact
    re-read or re-delivered for the same head fires
    nothing; a new head is a new condition and may fire
    again. The transition is the reconciler's trigger
    (``watch reconcile-act``): the routine case is
    repaired by the system and never reaches a human;
    the remedy on the event names the act it triggers."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    if f"{repo}|{pr}|{sha}|green" not in state["fired"]:
        return []
    if mergeable_for(state, repo, pr, sha) != "conflicting":
        return []
    key = f"{repo}|{pr}|{sha}|{UNMERGEABLE}"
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
            "verdict": "green",
            "mergeable": "conflicting",
            "transition": UNMERGEABLE,
            "title": UNMERGEABLE_TITLE,
            "remedy": UNMERGEABLE_REMEDY,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def _label_stale_transition(state, entry, sha, source, now) -> list[dict]:
    """The named transition — "entry label stale: the
    chain moved" — as its own event record, or nothing.
    It fires when a label-staleness read stands recorded
    for this head with at least one stale claim: unlike
    the green-unmergeable pair, the read completes the
    condition on its own, so the read's door
    (``watch label-check``) is the trigger. No verdict
    is required and none is implied — the record stands
    beside the verdict, in the mergeable condition's
    family. Dedup is per (repo, pr, head, condition):
    a re-read at the same head fires nothing; a new head
    whose claim still stands stale is a new condition
    and fires again. The event names each stale claim
    and the remedy — surface and trigger only: the
    correction is the landing step's (or the reconcile
    act's), never the watcher's."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    stale = label_stale_for(state, repo, pr, sha)
    if not stale:
        return []
    key = f"{repo}|{pr}|{sha}|{LABEL_STALE}"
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
            "mergeable": mergeable_for(state, repo, pr, sha),
            "transition": LABEL_STALE,
            "title": LABEL_STALE_TITLE,
            "remedy": LABEL_STALE_REMEDY,
            "stale": stale,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def _generated_stale_transition(state, entry, sha, verdict, source, now) -> list[dict]:
    """The named transition — "red, generated stale:
    main moved" — as its own event record, or nothing.
    It fires when three facts stand together for a
    head: the red verdict stands fired for it; the
    verdict's failing set is exactly the
    generated-surfaces check; and a base fact recorded
    for the head shows the base moved under it (the
    merge-base is not the base's standing head — a
    landing stands between the head and the base). A
    head the reconciler produced is excluded: its red
    flags as red-on-reconciled beside the verdict, and
    the act never answers its own product. Dedup is
    per (repo, pr, head, condition): the settle or the
    read that completes the triple fires it, whichever
    lands second; a re-read at the same head fires
    nothing, and a new head is a new condition. The
    transition is the reconciler's trigger (``watch
    reconcile-act``) in its generated form: the routine
    case is repaired by the system and never reaches a
    human; the remedy on the event names the act."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha or verdict.get("verdict") != "red":
        return []
    if f"{repo}|{pr}|{sha}|red" not in state["fired"]:
        return []
    failing = verdict.get("failing") or []
    if len(failing) != 1 or (failing[0].get("name") or "") != GENERATED_CHECK_NAME:
        return []
    if sha in reconciled_shas(state, repo, pr):
        return []
    fact = base_fact_for(state, repo, pr, sha)
    if not fact:
        return []
    base_head, merge_base = fact.get("base_head") or "", fact.get("merge_base") or ""
    if not base_head or not merge_base or base_head == merge_base:
        return []
    key = f"{repo}|{pr}|{sha}|{GENERATED_STALE}"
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
            "transition": GENERATED_STALE,
            "title": GENERATED_STALE_TITLE,
            "remedy": GENERATED_STALE_REMEDY,
            "base_head": base_head,
            "merge_base": merge_base,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]
