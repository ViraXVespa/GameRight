"""The pr-verify derivation's facts (issue #729):
the handed reads lifted into the fields the verdict
judges, and the dispatch between the merge verdict
and the landing verdict (the verdict builders stand
in ``statusprverdict``). Pure over the reads' values:
a payload that is not the canonical read's shape is
a plain-words problem, never a fabricated fact.
"""
from __future__ import annotations

from datetime import datetime

from .found import Found
from .statusprscan import scan_payload, scan_section
from .statusprverdict import landing_verdict, merge_verdict


def _parse_ts(value: object) -> datetime | None:
    """An ISO instant, or None: an unreadable stamp
    sorts as no stamp, never as a fabricated one."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def check_facts(payload: object) -> tuple[list[dict] | None, str | None]:
    """(kept runs, problem) for one check-runs read.

    The payload must be the canonical read's shape —
    a mapping with a ``check_runs`` list. Anything
    else is refused in plain words: a combined-status
    payload (the refused route's shape: a ``state``
    and a ``statuses`` list, no ``check_runs``) is
    named as that route's answer, so the artifact is
    recognisable on sight. Kept runs are the newest
    cluster per name: every run standing at its
    name's latest ``started_at``."""
    if not isinstance(payload, dict):
        return None, "the check-runs read is not the canonical read's shape (no object at its head)"
    runs = payload.get("check_runs")
    if not isinstance(runs, list):
        if "statuses" in payload or "state" in payload:
            return None, (
                "the check-runs read is a combined-status payload — "
                "the refused route's shape: get_status is not part of "
                "the route, and its answer (total_count 0 / \"pending\" "
                "forever where CI reports as check-runs) is an "
                "instrument artifact, never evidence about a PR; "
                "re-read through get_check_runs and re-run"
            )
        return None, (
            "the check-runs read carries no check_runs list — it is "
            "not the canonical read's shape; re-read through "
            "get_check_runs and re-run"
        )
    facts = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        facts.append(
            {
                "name": str(run.get("name") or ""),
                "status": str(run.get("status") or ""),
                "conclusion": run.get("conclusion"),
                "started": _parse_ts(run.get("started_at")),
                "head_sha": run.get("head_sha"),
            }
        )
    latest: dict[str, datetime | None] = {}
    for fact in facts:
        name = fact["name"]
        if name not in latest or (
            fact["started"] is not None
            and (latest[name] is None or fact["started"] > latest[name])
        ):
            latest[name] = fact["started"]
    kept = [fact for fact in facts if fact["started"] == latest[fact["name"]]]
    return kept, None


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
    kept, problem = check_facts(checks_payload)
    if problem is not None:
        return Found(
            lines=[f"PR verify refused: {problem}. No verdict was derived."],
            status="FAIL",
            fields={"state": "refused", "error": "bad-check-runs-read"},
        )
    pr = None
    if pr_payload is not None:
        pr, problem = pr_facts(pr_payload)
        if problem is not None:
            return Found(
                lines=[f"PR verify refused: {problem}. No verdict was derived."],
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
    return merge_verdict(kept, pr, scan_lines, scan_fields)

