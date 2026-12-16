"""The pr-verify derivation's facts (issue #729):
the handed reads lifted into the fields the verdict
judges, and the dispatch between the merge verdict
and the landing verdict (the verdict builders stand
in ``statusprverdict``). Pure over the reads' values:
a payload that is not the canonical read's shape is
a plain-words problem, never a fabricated fact.

The lift from the raw check-runs payload is an
explicit projection (issue #898): every run in the
payload is accounted for — judged, set aside in a
named contest, superseded by its cluster's standing
run, or named as a loss with the reason it could not
be attributed (a misshapen record, a head that is
not the PR's head, a run the cluster rule cannot
place). A loss is a finding on the verdict, never a
silent drop: the verdict computed over losses says
so on its face and does not certify.
"""
from __future__ import annotations

from datetime import datetime

from .found import Found
from .statusprscan import scan_payload, scan_section
from .statusprverdict import landing_verdict, merge_verdict
from .watchverdict import GREEN_CONCLUSIONS


def _settled(fact: dict) -> bool:
    return fact["status"] == "completed"


def _failing(fact: dict) -> bool:
    return _settled(fact) and fact["conclusion"] not in GREEN_CONCLUSIONS


def _judge_clusters(
    facts: list[dict],
) -> tuple[list[dict], list[dict]]:
    """(kept runs, contests) over one read's facts.

    The kept set is chosen per name in two steps.
    Within one check suite, the newest cluster rules
    as it always has: every run standing at the
    suite's latest ``started_at`` for that name, so a
    re-run inside a suite supersedes and duplicate
    names in one second are each read. Across suites
    the newest cluster alone is never the rule when
    the suites disagree (issue #865): one head can
    carry two Actions runs under different events —
    a push run and a pull_request run on the same
    commit — and the read carries no event field, so
    where one suite's standing run for a name stands
    settled and failing and another's stands green,
    the failure dominates and the green run is set
    aside, named in the contest. Where no suite
    fails, the newest cluster across suites rules as
    before; an unsettled suite beside a failure is
    judged beside it, so the head reads as a wait,
    never green over either."""
    by_name: dict[str, list[dict]] = {}
    for fact in facts:
        by_name.setdefault(fact["name"], []).append(fact)
    kept: list[dict] = []
    contests: list[dict] = []
    for name in sorted(by_name):
        groups: dict[object, list[dict]] = {}
        for fact in by_name[name]:
            groups.setdefault(fact.get("suite"), []).append(fact)
        standings: list[list[dict]] = []
        for group in groups.values():
            latest = None
            for fact in group:
                if fact["started"] is not None and (
                    latest is None or fact["started"] > latest
                ):
                    latest = fact["started"]
            standings.append(
                [fact for fact in group if fact["started"] == latest]
            )
        if len(standings) == 1:
            kept.extend(standings[0])
            continue
        failing_idx = {
            i for i, s in enumerate(standings) if any(_failing(f) for f in s)
        }
        unsettled_idx = {
            i
            for i, s in enumerate(standings)
            if any(not _settled(f) for f in s)
        }
        if failing_idx:
            judged = [
                fact
                for i, s in enumerate(standings)
                if i in failing_idx or i in unsettled_idx
                for fact in s
            ]
            aside = [
                fact
                for i, s in enumerate(standings)
                if i not in failing_idx and i not in unsettled_idx
                for fact in s
            ]
            kept.extend(judged)
            if aside:
                contests.append(
                    {"name": name, "judged": judged, "aside": aside}
                )
            continue
        latest = None
        for s in standings:
            for fact in s:
                if fact["started"] is not None and (
                    latest is None or fact["started"] > latest
                ):
                    latest = fact["started"]
        kept.extend(
            fact
            for s in standings
            for fact in s
            if fact["started"] == latest
        )
    return kept, contests


def _parse_ts(value: object) -> datetime | None:
    """An ISO instant, or None: an unreadable stamp
    sorts as no stamp, never as a fabricated one."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def _project_runs(
    runs: list, head_sha: str | None
) -> tuple[list[dict], list[dict]]:
    """(facts, losses): the explicit projection of
    the raw check-runs payload (issue #898).

    A run becomes a fact when it can be attributed:
    a record carrying a name, and — where the PR's
    head is known — a head that is that head or no
    head at all. Every other run is a loss, named
    with its reason: a record that is not a check-run
    object, or carries no name, is misshapen; a run
    carrying a different head is a head mismatch —
    evidence about another head, never judged as
    this one's and never dropped in silence. The
    lifted ``head_sha`` is spent here, on the
    attribution it was always carried for."""
    facts: list[dict] = []
    losses: list[dict] = []
    for position, run in enumerate(runs):
        if not isinstance(run, dict):
            losses.append(
                {
                    "reason": "misshapen",
                    "position": position,
                    "name": None,
                    "run_id": None,
                    "suite": None,
                    "head_sha": None,
                }
            )
            continue
        suite = run.get("check_suite")
        suite_id = suite.get("id") if isinstance(suite, dict) else None
        name = str(run.get("name") or "")
        if not name:
            losses.append(
                {
                    "reason": "misshapen",
                    "position": position,
                    "name": None,
                    "run_id": run.get("id"),
                    "suite": suite_id,
                    "head_sha": run.get("head_sha"),
                }
            )
            continue
        run_head = run.get("head_sha")
        if (
            head_sha
            and isinstance(run_head, str)
            and run_head
            and run_head != head_sha
        ):
            losses.append(
                {
                    "reason": "head-mismatch",
                    "position": position,
                    "name": name,
                    "run_id": run.get("id"),
                    "suite": suite_id,
                    "head_sha": run_head,
                }
            )
            continue
        facts.append(
            {
                "name": name,
                "status": str(run.get("status") or ""),
                "conclusion": run.get("conclusion"),
                "started": _parse_ts(run.get("started_at")),
                "head_sha": run_head,
                "run_id": run.get("id"),
                "suite": suite_id,
            }
        )
    return facts, losses


def check_facts(
    payload: object, head_sha: str | None = None
) -> tuple[list[dict] | None, list[dict], list[dict], str | None]:
    """(kept runs, contests, losses, problem) for
    one check-runs read.

    The payload must be the canonical read's shape —
    a mapping with a ``check_runs`` list. Anything
    else is refused in plain words: a combined-status
    payload (the refused route's shape: a ``state``
    and a ``statuses`` list, no ``check_runs``) is
    named as that route's answer, so the artifact is
    recognisable on sight. Kept runs are chosen by
    ``_judge_clusters``: the newest cluster per name
    within a check suite, and across suites a settled
    failure dominating a disagreeing green (issue
    #865), with each such contest naming the judged
    and set-aside runs. The projection's losses
    (issue #898) stand beside the kept runs: runs
    the projection could not attribute, and runs the
    cluster rule could not place — a fact standing
    in no kept run and no contest, carrying no
    readable ``started_at`` beside stamped runs of
    its name, is unseparable, named as a loss rather
    than vanishing. A superseded run is no loss: its
    cluster's standing run represents it, by the
    dedupe rule the derivation states."""
    if not isinstance(payload, dict):
        return None, [], [], "the check-runs read is not the canonical read's shape (no object at its head)"
    runs = payload.get("check_runs")
    if not isinstance(runs, list):
        if "statuses" in payload or "state" in payload:
            return None, [], [], (
                "the check-runs read is a combined-status payload — "
                "the refused route's shape: get_status is not part of "
                "the route, and its answer (total_count 0 / \"pending\" "
                "forever where CI reports as check-runs) is an "
                "instrument artifact, never evidence about a PR; "
                "re-read through get_check_runs and re-run"
            )
        return None, [], [], (
            "the check-runs read carries no check_runs list — it is "
            "not the canonical read's shape; re-read through "
            "get_check_runs and re-run"
        )
    facts, losses = _project_runs(runs, head_sha)
    kept, contests = _judge_clusters(facts)
    accounted = {id(fact) for fact in kept}
    for contest in contests:
        accounted.update(id(fact) for fact in contest["judged"])
        accounted.update(id(fact) for fact in contest["aside"])
    for fact in facts:
        if id(fact) not in accounted and fact["started"] is None:
            losses.append(
                {
                    "reason": "unseparable",
                    "position": None,
                    "name": fact["name"],
                    "run_id": fact["run_id"],
                    "suite": fact["suite"],
                    "head_sha": fact["head_sha"],
                }
            )
    return kept, contests, losses, None


def pr_facts(payload: object) -> tuple[dict | None, str | None]:
    """(facts, problem) for one pull-request read:
    the fields the verdict judges, lifted from the
    connector's PR object. A payload without a PR's
    state is not a PR read."""
    if not isinstance(payload, dict) or not isinstance(payload.get("state"), str):
        return None, "the PR read is not a pull-request read (no state at its head)"
    head = payload.get("head") if isinstance(payload.get("head"), dict) else {}
    return (
        {
            "state": payload["state"].lower(),
            "merged_at": payload.get("merged_at"),
            "merge_commit_sha": payload.get("merge_commit_sha"),
            "mergeable_state": payload.get("mergeable_state"),
            "mergeable": payload.get("mergeable"),
            "draft": bool(payload.get("draft")),
            "head_sha": head.get("sha"),
            "head_ref": head.get("ref"),
        },
        None,
    )


def judge(checks_payload: object, pr_payload: object | None,
          issue_payload: object | None) -> Found:
    """The verdict over the handed reads. Pure: the
    reads are values, the verdict is derived, and no
    state stands that the reads do not carry."""
    # The PR read is lifted first so its head can
    # denominate the check projection's attribution
    # (issue #898); its problem is held, not reported,
    # until the check read's own problem — the older
    # refusal — has had its say, so the refusal order
    # over two bad reads stands as it stood.
    pr = None
    pr_problem = None
    if pr_payload is not None:
        pr, pr_problem = pr_facts(pr_payload)
    head_sha = pr["head_sha"] if pr is not None else None
    kept, contests, losses, problem = check_facts(checks_payload, head_sha)
    if problem is not None:
        return Found(
            lines=[f"PR verify refused: {problem}. No verdict was derived."],
            status="FAIL",
            fields={"state": "refused", "error": "bad-check-runs-read"},
        )
    if pr_problem is not None:
        return Found(
            lines=[f"PR verify refused: {pr_problem}. No verdict was derived."],
            status="FAIL",
            fields={"state": "refused", "error": "bad-pr-read"},
        )
    # The body scan (issue #787) reads the PR read's
    # own text — the same payload, no second route —
    # and composes with either verdict as its named
    # section.
    scan_lines, scan_fields = scan_section(scan_payload(pr_payload))
    if pr is not None and pr["state"] == "closed" and pr["merged_at"]:
        return landing_verdict(pr, issue_payload, scan_lines, scan_fields)
    return merge_verdict(kept, pr, scan_lines, scan_fields, contests, losses)

