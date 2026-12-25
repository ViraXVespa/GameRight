from __future__ import annotations
from datetime import datetime, timezone
from .. import watch, watchverdict


RESIDUAL_CARRIED = "residual-carried"


RESIDUAL_CARRIED_TITLE = "residual carried: red on main too"


RESIDUAL_CARRIED_REMEDY = (
    "the red stands on the repo's one standing residuals "
    "item; no landing is taxed for it — the fix lands "
    "forward as its own change"
)


RESIDUAL_CLEARED = "residual-cleared"


RESIDUAL_CLEARED_TITLE = "residual cleared: the fix landed forward"


def _iso(now: datetime | None) -> str:
    moment = now if now is not None else datetime.now(timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _groups(payload: dict) -> dict[str, list[dict]]:
    """One check-runs read's runs grouped by head
    sha, in the reconciler's fact shape."""
    groups: dict[str, list[dict]] = {}
    for run in payload.get("check_runs") or []:
        fact = {k: run.get(k) or "" for k in ("name", "status", "started_at")}
        fact["conclusion"] = run.get("conclusion")
        groups.setdefault(run.get("head_sha") or "", []).append(fact)
    return groups


def main_standing(payload: dict) -> dict:
    """The base branch's standing from one check-runs
    read assembled for its current head: the settled
    judgement over the head's runs. A read carrying
    several heads is judged at the head whose runs
    started latest (the newest head the read knows);
    a tie goes to the larger group, then to the
    later sha, so the choice never depends on file
    order. An unsettled or empty read settles
    nothing: its standing says so, and no fact is
    taken from it."""
    groups = _groups(payload)
    groups.pop("", None)
    if not groups:
        return {"sha": "", "settled": False, "verdict": None, "failing": [], "runs": 0}

    def key(item):
        sha, runs = item
        latest = max((run.get("started_at") or "") for run in runs)
        return (latest, len(runs), sha)

    sha, runs = max(groups.items(), key=key)
    verdict = watchverdict.verdict_for_runs(runs)
    return {
        "sha": sha,
        "settled": verdict["settled"],
        "verdict": verdict["verdict"],
        "failing": verdict["failing"],
        "runs": len(runs),
    }


def note_main(state: dict, repo: str, standing: dict, now=None) -> None:
    """Record one settled main standing for a repo.
    Only a settled read is recorded: an unsettled
    read is an absence of knowledge and never
    overwrites the standing fact, exactly as an
    unreadable mergeable state never does."""
    if not standing.get("settled"):
        return
    state.setdefault("main", {})[repo] = {
        "sha": standing["sha"],
        "verdict": standing["verdict"],
        "failing": standing["failing"],
        "at": _iso(now),
    }


def main_fact(state: dict, repo: str) -> dict | None:
    """The recorded settled standing of a repo's
    base branch, or None when no settled read of it
    stands — attribution then cannot run, and the
    queue says so rather than guessing."""
    fact = (state.get("main") or {}).get(repo)
    return fact if isinstance(fact, dict) and fact.get("sha") else None
