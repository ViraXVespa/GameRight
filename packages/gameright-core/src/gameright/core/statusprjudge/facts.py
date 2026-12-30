from __future__ import annotations
from ..found import Found
from ..statusprscan import scan_payload, scan_section
from ..statusprverdict import landing_verdict, merge_verdict
from .clusters import _judge_clusters
from .project import _project_runs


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
    ``_judge_clusters``: a completed run superseded
    by a successor — a run of the same name that
    started after its completion (GR #2923) —
    drops first, represented by its successor; then
    the newest cluster per name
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
    # state the check projection's attribution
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
