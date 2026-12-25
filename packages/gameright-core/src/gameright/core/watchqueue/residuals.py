from __future__ import annotations
from .. import watch, watchverdict
from .main import RESIDUAL_CARRIED, RESIDUAL_CARRIED_REMEDY, RESIDUAL_CARRIED_TITLE, RESIDUAL_CLEARED, RESIDUAL_CLEARED_TITLE, _groups, _iso


def attribute(failing: list, main_failing: list) -> tuple[list, list]:
    """(own, carried): one red's failing runs split
    by attribution. A run whose name also fails on
    the base branch's settled head is red on main
    too and carries; the rest are the red's own.
    Attribution is by run name — the same check,
    red in both places — never by conclusion, which
    is the run's own business in each place."""
    on_main = {fact.get("name") for fact in main_failing if isinstance(fact, dict)}
    own, carried = [], []
    for fact in failing:
        (carried if fact.get("name") in on_main else own).append(fact)
    return own, carried


def residuals_item(state: dict, repo: str) -> dict:
    """The repo's one standing residuals item: the
    record carried reds stand on. Created empty on
    first touch; its runs are {name, conclusion,
    since_sha, first_at, last_at} in the order they
    were carried."""
    item = state.setdefault("residuals", {}).setdefault(
        repo, {"runs": [], "updated_at": ""}
    )
    if not isinstance(item.get("runs"), list):
        item["runs"] = []
    return item


def _residual_event(state, repo, sha, transition, title, run, source, now, destination, remedy=""):
    key = f"{repo}|main|{sha}|{transition}:{run}"
    if key in state["fired"]:
        return None
    state["fired"].append(key)
    record = {
        "kind": watchverdict.EVENT_KIND,
        "version": watchverdict.EVENT_VERSION,
        "repo": repo,
        "pr": 0,
        "head_sha": sha,
        "verdict": "",
        "mergeable": "unknown",
        "transition": transition,
        "title": title,
        "run": run,
        "destination": destination,
        "source": source,
        "fired_at": _iso(now),
    }
    if remedy:
        record["remedy"] = remedy
    return record


def note_residuals(state: dict, repo: str, standing: dict, source: str, now, destination: str) -> list[dict]:
    """Fold one settled main standing into the
    repo's residuals item and return the transition
    records it fires. A failing run not standing on
    the item is carried onto it (residual-carried);
    a run standing on the item that a settled read
    no longer fails has cleared (residual-cleared —
    the fix landed forward). An unsettled standing
    folds nothing: what main carries is not known
    from a read that has not settled."""
    if not standing.get("settled"):
        return []
    item = residuals_item(state, repo)
    sha = standing["sha"]
    failing = {fact.get("name"): fact for fact in standing["failing"]}
    events = []
    standing_names = {row["name"] for row in item["runs"]}
    for name, fact in failing.items():
        if name in standing_names:
            for row in item["runs"]:
                if row["name"] == name:
                    row["conclusion"] = fact.get("conclusion")
                    row["last_at"] = _iso(now)
            continue
        item["runs"].append(
            {
                "name": name,
                "conclusion": fact.get("conclusion"),
                "since_sha": sha,
                "first_at": _iso(now),
                "last_at": _iso(now),
            }
        )
        event = _residual_event(
            state, repo, sha, RESIDUAL_CARRIED, RESIDUAL_CARRIED_TITLE,
            name, source, now, destination, RESIDUAL_CARRIED_REMEDY,
        )
        if event is not None:
            events.append(event)
    kept = []
    for row in item["runs"]:
        if row["name"] in failing:
            kept.append(row)
            continue
        event = _residual_event(
            state, repo, sha, RESIDUAL_CLEARED, RESIDUAL_CLEARED_TITLE,
            row["name"], source, now, destination,
        )
        if event is not None:
            events.append(event)
    item["runs"] = kept
    item["updated_at"] = _iso(now)
    return events


def pr_standing(state: dict, entry: dict, payload: dict | None, pr_read: dict | None, main: dict | None) -> dict:
    """One registered PR's standing for the queue,
    judged from its saved reads: {standing, sha,
    verdict, failing, own, carried, mergeable,
    problem}. The standing classes: ready (settled
    green, mergeable clean), held (settled green,
    standing conflicting — the reconcile act is its
    remedy), waiting (its checks have not settled),
    red (settled red; own and carried name its
    attribution when a settled main fact stands),
    unverified (settled green, mergeable unread —
    green a desk cannot yet state mergeable),
    unknown (no read stands, or the read cannot
    name the PR's standing head)."""
    repo, pr = entry["repo"], int(entry["pr"])
    base = {
        "pr": pr, "standing": "unknown", "sha": "", "verdict": None,
        "failing": [], "own": [], "carried": [], "mergeable": "unknown",
        "problem": "",
    }
    if payload is None:
        base["problem"] = "no check-runs read stands for it in the reads"
        return base
    groups = _groups(payload)
    groups.pop("", None)
    head = ""
    if isinstance(pr_read, dict):
        pr_obj = pr_read.get("pull_request")
        if not isinstance(pr_obj, dict):
            pr_obj = pr_read
        head = ((pr_obj.get("head") or {}).get("sha")) or ""
    if head and head not in groups:
        base["sha"] = head
        base["problem"] = "the check-runs read carries no runs for the PR's standing head"
        return base
    if not head:
        if len(groups) == 1:
            head = next(iter(groups))
        elif not groups:
            base["problem"] = "the check-runs read carries no runs"
            return base
        else:
            base["problem"] = "the check-runs read carries several heads and no PR read names the standing one"
            return base
    base["sha"] = head
    verdict = watchverdict.verdict_for_runs(groups[head])
    if not verdict["settled"]:
        base["standing"] = "waiting"
        return base
    base["verdict"] = verdict["verdict"]
    base["failing"] = verdict["failing"]
    if isinstance(pr_read, dict):
        pr_obj = pr_read.get("pull_request")
        if not isinstance(pr_obj, dict):
            pr_obj = pr_read
        base["mergeable"] = watchverdict.mergeable_from_pr(pr_obj)
    else:
        base["mergeable"] = watchverdict.mergeable_for(state, repo, pr, head)
    if verdict["verdict"] == "red":
        base["standing"] = "red"
        if main is not None:
            base["own"], base["carried"] = attribute(verdict["failing"], main.get("failing") or [])
        return base
    if base["mergeable"] == "clean":
        base["standing"] = "ready"
    elif base["mergeable"] == "conflicting":
        base["standing"] = "held"
    else:
        base["standing"] = "unverified"
    return base


def queue_order(standings: list[dict]) -> dict:
    """The stated order over one repo's
    standings, in registration order (the order the
    standings stand in the list): the ready landings
    in that order, exactly one named next, the rest
    ready-but-behind — their standings provisional,
    to be re-read after the landing ahead of them
    lands. Non-ready standings keep their classes;
    nothing is reordered by readiness, so the order
    a desk reads is the order watches were taken up."""
    ready = [row for row in standings if row["standing"] == "ready"]
    return {
        "next": ready[0]["pr"] if ready else 0,
        "ready": [row["pr"] for row in ready],
        "behind": [row["pr"] for row in ready[1:]],
    }
