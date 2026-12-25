from __future__ import annotations
from datetime import datetime, timezone
from .mergeable import _event, find_registration, mergeable_for, mergeable_from_pr, note_mergeable, verdict_for_runs
from .transitions import _generated_stale_transition, _unmergeable_transition
from .flags import _red_on_reconciled
from .waiting import _waiting_conflicted_transition
from .facts import note_base_fact


def _resolve(state, repo, prs, branch) -> list[dict]:
    """The registrations an event set belongs to: named by
    the payloads' pull_requests when they carry any, else
    by the registration's recorded head branch."""
    regs = [r for r in state["registrations"] if r["repo"] == repo]
    if prs:
        return [r for r in regs if int(r["pr"]) in prs]
    if branch:
        return [r for r in regs if r.get("branch") and r["branch"] == branch]
    return []


def _evaluate(state, repo, sha, source, now) -> list[dict]:
    """Fire what the facts for one (repo, sha) now settle.
    Every known suite for the sha must stand completed
    with its run count met."""
    suites = [s for s in state["suites"].values() if s["repo"] == repo and s["sha"] == sha]
    if not suites:
        return []
    runs = [r for r in state["runs"].values() if r["repo"] == repo and r["sha"] == sha]
    for suite in suites:
        if not suite["completed"] or suite["expected"] is None:
            return []
        if sum(1 for r in runs if r["suite"] == suite["id"]) < suite["expected"]:
            return []
    verdict = verdict_for_runs(runs)
    if not verdict["settled"]:
        return []
    prs: set[int] = set()
    branch = ""
    for fact in suites + runs:
        prs.update(fact["prs"])
        branch = branch or fact["branch"]
    events = []
    for entry in _resolve(state, repo, prs, branch):
        mergeable = mergeable_for(state, repo, int(entry["pr"]), sha)
        event = _event(state, entry, sha, verdict, len(runs), source, now, mergeable)
        if event is not None:
            events.append(event)
            events.extend(_red_on_reconciled(state, entry, sha, verdict, source, now))
        events.extend(_unmergeable_transition(state, entry, sha, source, now))
        events.extend(_generated_stale_transition(state, entry, sha, verdict, source, now))
    return events


def apply_event(state: dict, event_type: str, payload: dict, now: datetime | None = None) -> list[dict]:
    """Fold one webhook delivery (``check_run`` or
    ``check_suite``) into the state and return the events
    it settles (usually none). A ``pull_request`` delivery
    settles nothing itself: it carries the PR's mergeable
    fact, which is noted against its head sha — and when
    that fact completes the green-but-conflicting pair
    for a head whose green already fired, the delivery
    fires the named transition; a conflicting fact for a
    head no verdict stands fired for fires the
    waiting-conflicted transition instead (issue #1576).
    Other types change nothing."""
    repo = ((payload.get("repository") or {}).get("full_name")) or ""
    if not repo:
        return []
    if event_type == "pull_request":
        pr_obj = payload.get("pull_request") or {}
        number = pr_obj.get("number")
        if number is None:
            return []
        sha = ((pr_obj.get("head") or {}).get("sha")) or ""
        note_mergeable(state, repo, int(number), mergeable_from_pr(pr_obj), sha)
        entry = find_registration(state, repo, int(number))
        if entry is None:
            return []
        events = _unmergeable_transition(state, entry, sha, "webhook", now)
        events.extend(_waiting_conflicted_transition(state, entry, sha, "webhook", now))
        return events
    if event_type == "check_run":
        run = payload.get("check_run") or {}
        suite = run.get("check_suite") or {}
        sha = run.get("head_sha") or ""
        if not sha or run.get("id") is None:
            return []
        pulls = run.get("pull_requests") or []
        branch = ""
        for pull in pulls:
            branch = ((pull.get("head") or {}).get("ref")) or branch
        state["runs"][f"{repo}|{suite.get('id')}|{run['id']}"] = {
            "repo": repo,
            "suite": suite.get("id"),
            "name": run.get("name") or "",
            "status": run.get("status") or "",
            "conclusion": run.get("conclusion"),
            "sha": sha,
            "prs": [p["number"] for p in pulls],
            "branch": branch,
        }
        return _evaluate(state, repo, sha, "webhook", now)
    if event_type == "check_suite":
        suite = payload.get("check_suite") or {}
        sha = suite.get("head_sha") or ""
        if not sha or suite.get("id") is None:
            return []
        state["suites"][f"{repo}|{suite['id']}"] = {
            "repo": repo,
            "id": suite["id"],
            "sha": sha,
            "expected": suite.get("latest_check_runs_count"),
            "completed": suite.get("status") == "completed" or payload.get("action") == "completed",
            "prs": [p["number"] for p in suite.get("pull_requests") or []],
            "branch": suite.get("head_branch") or "",
        }
        return _evaluate(state, repo, sha, "webhook", now)
    return []


def apply_check_runs(
    state: dict,
    repo: str,
    pr: int,
    payload: dict,
    now: datetime | None = None,
    pr_read: dict | None = None,
    base_fact: dict | None = None,
) -> list[dict]:
    """The reconciler's door into the same verdict: one
    ``get_check_runs`` read for one registered PR (the
    fallback for a missed delivery). Runs group by head
    sha, each group judged by ``verdict_for_runs``; a
    settled group fires unless the webhook already fired
    that verdict for that sha. ``pr_read`` — the saved
    pull-request read for the same PR, when the desk
    saved one — notes its mergeable fact before the
    groups judge, so the condition rides this path
    exactly as it rides the webhook path. A run
    carrying no head sha of its own — the connector's
    reduced read is that shape — groups under the PR
    read's head sha when one stands beside the read:
    the restoration lives here, in the machinery, not
    in each consumer of the fallback path. Runs with
    a sha keep their own grouping untouched, and a
    read with neither run shas nor a PR read settles
    nothing, as before. ``base_fact`` — the saved base
    fact for the same PR (``{head_sha, base_head,
    merge_base}``, the host's compare read in the
    watcher's own shape), when the caller saved one —
    is noted before the groups judge, so the
    generated-staleness condition can complete on this
    path; no fact stands on the webhook path, where the
    condition therefore never fires. The PR read's
    mergeable fact also completes the waiting-conflicted
    condition (issue #1576) for its own head, judged
    after the groups whether they settled or not."""
    entry = find_registration(state, repo, pr)
    if entry is None:
        return []
    beside_sha = ""
    if isinstance(pr_read, dict):
        pr_obj = pr_read.get("pull_request")
        if not isinstance(pr_obj, dict):
            pr_obj = pr_read
        fact_sha = ((pr_obj.get("head") or {}).get("sha")) or ""
        beside_sha = fact_sha
        note_mergeable(state, repo, pr, mergeable_from_pr(pr_obj), fact_sha)
    if isinstance(base_fact, dict):
        # The base fact (issue #1846): the compare read's
        # answer for one head, noted before the groups
        # judge so the generated-staleness condition
        # rides this path exactly as the mergeable fact
        # does. Its own head sha keys it; a fact carrying
        # none keys nothing and is not noted.
        fact_head = base_fact.get("head_sha") or beside_sha
        if fact_head:
            note_base_fact(
                state, repo, pr, fact_head,
                base_fact.get("base_head") or "",
                base_fact.get("merge_base") or "",
            )
    groups: dict[str, list[dict]] = {}
    for run in payload.get("check_runs") or []:
        fact = {k: run.get(k) or "" for k in ("name", "status")}
        fact["conclusion"] = run.get("conclusion")
        groups.setdefault(run.get("head_sha") or beside_sha, []).append(fact)
    events = []
    for sha, runs in groups.items():
        if not sha:
            continue
        verdict = verdict_for_runs(runs)
        if not verdict["settled"]:
            continue
        event = _event(
            state, entry, sha, verdict, len(runs), "reconcile", now,
            mergeable_for(state, repo, pr, sha),
        )
        if event is not None:
            events.append(event)
            events.extend(_red_on_reconciled(state, entry, sha, verdict, "reconcile", now))
        events.extend(_unmergeable_transition(state, entry, sha, "reconcile", now))
        events.extend(_generated_stale_transition(state, entry, sha, verdict, "reconcile", now))
    if beside_sha:
        # The waiting-conflicted condition (issue #1576)
        # judges the PR read's own head after the groups,
        # settled or not: a head whose checks never
        # settled is exactly the head the loop above
        # cannot speak for, and its mergeable fact stands
        # noted from the same read. The read's own runs
        # for the head are its standing check activity. A
        # head a group just settled is excluded by the
        # condition itself — its verdict stands fired.
        events.extend(_waiting_conflicted_transition(
            state, entry, beside_sha, "reconcile", now,
            active=bool(groups.get(beside_sha)),
        ))
    return events
