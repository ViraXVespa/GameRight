"""The pr-verify verdicts (issue #729): the merge
verdict and the landing verdict, built from the
facts ``statusprjudge`` lifts from the handed reads.
Each verdict states its halves separately before
their conjunction, names every reason it rests on,
and passes only on the state its name claims — no
vacuous pass over an unread or unsettled half.
Both verdicts carry the body-scan section (issue
#787, ``statusprscan``): it flags, never moves state.
The merge verdict also carries the projection's
losses (issue #898): runs in the raw payload the
projection could not attribute, named with their
reasons — and a verdict computed over losses does
not certify, so the read never reads cleaner than
its evidence.
"""
from __future__ import annotations

from .found import Found
from .watchverdict import GREEN_CONCLUSIONS

_GREEN = GREEN_CONCLUSIONS
# GitHub's mergeable_state words that carry no
# conflict (the watch verdict's clean set, minus
# draft: a draft is the author's own hold, and a
# merge gate names it rather than passing it).
_MERGEABLE_STATES = ("clean", "unstable", "behind", "blocked", "has_hooks")


def _describe(fact: dict) -> str:
    """One judged run's identity, as the verdict
    names it: the job's name with its run and suite
    where the read carries them."""
    text = fact["name"]
    if fact.get("run_id") is not None:
        text += f" (run {fact['run_id']}"
        if fact.get("suite") is not None:
            text += f", suite {fact['suite']}"
        text += ")"
    elif fact.get("suite") is not None:
        text += f" (suite {fact['suite']})"
    return text


def _describe_loss(loss: dict) -> str:
    """One projection loss's identity, as the verdict
    names it: the run's name with its run and suite
    where the record carries them, else the record's
    place in the payload."""
    if loss.get("name"):
        text = loss["name"]
        if loss.get("run_id") is not None:
            text += f" (run {loss['run_id']}"
            if loss.get("suite") is not None:
                text += f", suite {loss['suite']}"
            text += ")"
        elif loss.get("suite") is not None:
            text += f" (suite {loss['suite']})"
        return text
    if loss.get("run_id") is not None:
        return f"the run record carrying run id {loss['run_id']}"
    return f"the run record at position {loss.get('position')}"


def _loss_line(loss: dict, head_sha: str | None) -> str:
    """One loss stated in plain words, with the
    reason it could not be attributed."""
    named = _describe_loss(loss)
    if loss["reason"] == "head-mismatch":
        return (
            f"PR verify: a run in the read was not judged — "
            f"{named} carries head_sha {loss['head_sha']}, where "
            f"the PR read's head stands {head_sha}: the two reads "
            f"cover different heads for this run. It is named as "
            f"a loss — not judged as this head's evidence, and "
            f"not dropped in silence."
        )
    if loss["reason"] == "unseparable":
        return (
            f"PR verify: a run in the read was not judged — "
            f"{named} carries no readable started_at, so the "
            f"cluster rule cannot place it beside the stamped "
            f"runs of its name. It is named as a loss — not "
            f"judged, and not dropped in silence."
        )
    if loss.get("name") is None and loss.get("run_id") is not None:
        detail = "carries no name — there is no check to attribute it to"
    elif loss.get("name") is None:
        detail = (
            "is not a check-run object — it carries no name, "
            "status or head to attribute"
        )
    else:
        detail = "could not be read as a check run"
    return (
        f"PR verify: a run record in the read was not judged — "
        f"{named} {detail}. It is named as a loss, never "
        f"fabricated into a verdict."
    )


def merge_verdict(kept: list[dict], pr: dict | None,
                  scan_lines=None, scan_fields=None,
                  contests=None, losses=None) -> Found:
    losses = list(losses or [])
    if pr is not None and pr["state"] == "closed":
        # Closed without a merge instant (the merged
        # case is the landing verdict, judged before
        # this): the PR was closed unmerged, and no
        # check state makes it mergeable.
        return Found(
            lines=[
                "PR verify: the PR read stands closed with no "
                "merge instant — the PR was closed unmerged, and "
                "there is nothing to merge."
            ]
            + list(scan_lines or []),
            status="FAIL",
            fields={"state": "closed-unmerged", "runs": len(kept),
                    "judged_runs": [_describe(fact) for fact in kept],
                    "contested": sorted(
                        contest["name"] for contest in (contests or [])
                    ),
                    "losses": [_describe_loss(loss) for loss in losses],
                    "lost_runs": len(losses),
                    **(scan_fields or {})},
        )
    lines: list[str] = []
    settled = [fact for fact in kept if fact["status"] == "completed"]
    outstanding = [fact for fact in kept if fact["status"] != "completed"]
    failing = [
        fact
        for fact in settled
        if fact["conclusion"] not in _GREEN
    ]
    fields: dict = {
        "runs": len(kept),
        "settled": len(settled),
        "outstanding": len(outstanding),
        "failing": sorted(fact["name"] for fact in failing),
        "judged_runs": [_describe(fact) for fact in kept],
        "contested": sorted(
            contest["name"] for contest in (contests or [])
        ),
        "losses": [_describe_loss(loss) for loss in losses],
        "lost_runs": len(losses),
    }
    if pr is not None:
        fields["mergeable_state"] = pr["mergeable_state"]
    # The check half, stated on its own before the
    # conjunction — the verdict never folds the two
    # halves into one colour.
    if not kept and losses:
        check_state = "partial"
        lines.append(
            f"PR verify: the check-runs read carries "
            f"{len(losses)} run(s) but none could be attributed "
            "to this head — an unattributable read is not a "
            "state, and nothing is concluded from it; the "
            "losses are named below."
        )
    elif not kept:
        check_state = "empty"
        lines.append(
            "PR verify: the check-runs read carries no runs — an "
            "empty read is not a state, and nothing is concluded "
            "from it."
        )
    elif outstanding:
        check_state = "unsettled"
        names = ", ".join(sorted(fact["name"] for fact in outstanding))
        lines.append(
            f"PR verify: {len(outstanding)} of {len(kept)} kept "
            f"run(s) stand unsettled ({names}) — a run in progress "
            "is a wait, not a colour; only settled runs count as "
            "verdicts."
        )
    elif failing:
        check_state = "red"
        detail = ", ".join(
            f"{fact['name']} ({fact['conclusion']})"
            for fact in sorted(failing, key=lambda fact: fact["name"])
        )
        lines.append(f"PR verify: the settled runs stand red — {detail}.")
    else:
        check_state = "green"
        lines.append(
            f"PR verify: all {len(settled)} kept run(s) stand "
            "settled and green (success, or skipped/neutral by the "
            "workflow's own design)."
        )
    # The dual-event contests (issue #865): a name
    # whose suites disagreed, judged on the failing
    # run with the green run set aside — each contest
    # names the judged run(s) and the set-aside
    # run(s), so the read shows what it judged.
    for contest in contests or []:
        judged = ", ".join(
            f"{_describe(fact)} ({fact['conclusion'] or fact['status']})"
            for fact in contest["judged"]
        )
        aside = ", ".join(
            f"{_describe(fact)} ({fact['conclusion'] or fact['status']})"
            for fact in contest["aside"]
        )
        lines.append(
            f"PR verify: '{contest['name']}' stands in more than "
            f"one check suite on this head and the suites "
            f"disagree — the verdict judges {judged}; set aside: "
            f"{aside}. Where clusters disagree a failure "
            f"dominates: the newest cluster alone never carries "
            f"a name over a failure standing in another suite."
        )
    # The projection's losses (issue #898): every run
    # in the raw payload is accounted for — judged,
    # set aside in a contest named above, superseded
    # by its cluster's standing run, or named here
    # with the reason it could not be attributed. A
    # verdict computed over losses says so on its
    # face; the conjunction below does not certify it.
    for loss in losses:
        lines.append(
            _loss_line(loss, pr["head_sha"] if pr is not None else None)
        )
    if losses and kept:
        lines.append(
            f"PR verify: the judged half above rests on a partial "
            f"read — {len(losses)} run(s) in the payload could "
            "not be attributed and stand named as losses; the "
            "verdict does not read cleaner than that evidence."
        )
    if pr is not None and pr["head_sha"] and kept:
        shas = {fact["head_sha"] for fact in kept if fact["head_sha"]}
        if shas and pr["head_sha"] not in shas:
            lines.append(
                "PR verify: the check-runs read's head_sha does not "
                "match the PR read's head — the reads may cover "
                "different heads; re-read both before acting on "
                "this verdict."
            )
    # The mergeability half.
    if pr is None:
        mergeable = "unread"
        lines.append(
            "PR verify: no PR read was handed — mergeability "
            "stands unread, and an unread half certifies nothing."
        )
    elif pr["draft"]:
        mergeable = "draft"
        lines.append(
            "PR verify: the PR stands as a draft — the author's "
            "own hold, named rather than passed."
        )
    elif pr["mergeable_state"] == "dirty" or pr["mergeable"] is False:
        mergeable = "conflicting"
        lines.append(
            "PR verify: the PR read stands conflicting "
            "(mergeable_state: dirty) — the obstacle is the "
            "branch, not the queue; zero CI runs beside a "
            "conflict is the conflict's own shape, not a quiet "
            "queue."
        )
    elif pr["mergeable_state"] in _MERGEABLE_STATES:
        mergeable = "mergeable"
        lines.append(
            f"PR verify: the PR read stands mergeable "
            f"(mergeable_state: {pr['mergeable_state']})."
        )
    else:
        mergeable = "unknown"
        lines.append(
            "PR verify: the PR read's mergeable_state stands "
            f"{pr['mergeable_state']!r} — not a state this "
            "verdict can certify; re-read the PR before "
            "concluding."
        )
    # The body-scan section (issue #787).
    lines.extend(scan_lines or [])
    # The conjunction. Losses bar the pass outright:
    # a verdict computed over a partial read does not
    # certify, however green the judged half stands.
    if check_state == "green" and mergeable == "mergeable" and not losses:
        state = "mergeable"
        lines.append(
            "PR verify: MERGEABLE — settled green and mergeable; "
            "the merge may be made on this read."
        )
        status = "PASS"
    elif mergeable == "conflicting":
        state = "conflicting"
        lines.append(
            "PR verify: NOT MERGEABLE — the branch conflicts; "
            "resolve on the branch (merge the base in, regenerate "
            "what the tree generates, re-verify on fresh reads), "
            "never merge around it."
        )
        status = "FAIL"
    elif mergeable == "draft":
        state = "draft"
        lines.append("PR verify: NOT MERGEABLE — the PR is a draft.")
        status = "FAIL"
    elif losses:
        state = "partial-read"
        lines.append(
            "PR verify: NOT MERGEABLE — the check read was "
            "partial: run(s) in the payload could not be "
            "attributed, named above as losses, so this verdict "
            "certifies no half of the read; re-read the check "
            "state for the PR's head through get_check_runs "
            "and re-run."
        )
        status = "FAIL"
    elif check_state == "empty" and mergeable != "conflicting":
        state = "empty-read"
        lines.append(
            "PR verify: NOT MERGEABLE — the empty read concludes "
            "nothing; re-read the check state and re-run before "
            "concluding anything."
        )
        status = "FAIL"
    elif mergeable == "unread":
        state = "unverified"
        lines.append(
            "PR verify: NOT MERGEABLE — mergeability was never "
            "read; hand the PR read (--pr-read) and re-run."
        )
        status = "FAIL"
    elif check_state == "unsettled":
        state = "unsettled"
        lines.append(
            "PR verify: NOT MERGEABLE YET — the standing runs "
            "have not settled; the wait is the verdict."
        )
        status = "FAIL"
    elif check_state == "red":
        state = "red"
        lines.append(
            "PR verify: NOT MERGEABLE — the settled runs stand "
            "red, named above."
        )
        status = "FAIL"
    else:
        state = "unverified"
        lines.append(
            "PR verify: NOT MERGEABLE — a half of the verdict "
            "stands uncertified, named above; re-read and re-run."
        )
        status = "FAIL"
    fields.update(scan_fields or {})
    fields["state"] = state
    fields["checks"] = check_state
    fields["mergeability"] = mergeable
    return Found(lines=lines, status=status, fields=fields)


def landing_verdict(pr: dict, issue_payload: object | None,
                    scan_lines=None, scan_fields=None) -> Found:
    lines = [
        f"PR verify: the PR read stands closed with a merge "
        f"instant ({pr['merged_at']}) — the PR stands merged"
        + (
            f" at {pr['merge_commit_sha']}."
            if pr["merge_commit_sha"]
            else "."
        )
    ]
    fields: dict = {"state": "landed", "merged_at": pr["merged_at"],
                    **(scan_fields or {})}
    status = "PASS"
    if issue_payload is not None:
        if not isinstance(issue_payload, dict) or not isinstance(
            issue_payload.get("state"), str
        ):
            lines.append(
                "PR verify: the issue read handed is not an issue "
                "read (no state at its head) — the landing's issue "
                "half stands unread."
            )
            fields["state"] = "refused"
            fields["error"] = "bad-issue-read"
            return Found(lines=lines, status="FAIL", fields=fields)
        issue_state = issue_payload["state"].lower()
        fields["issue_state"] = issue_state
        if issue_state == "closed":
            lines.append(
                "PR verify: the closing issue stands closed on "
                "its read — the landing's record agrees with the "
                "merge."
            )
        else:
            lines.append(
                "PR verify: the closing issue stands OPEN on its "
                "read — auto-close can miss; close it by hand, "
                "with the landing note, before this landing is "
                "called verified."
            )
            fields["state"] = "landed-issue-open"
            status = "FAIL"
    else:
        lines.append(
            "PR verify: no issue read was handed — the landing's "
            "issue half stands unread; hand it (--issue-read) to "
            "verify the closure from the record."
        )
    # The body-scan section (issue #787), as on
    # the merge verdict.
    lines.extend(scan_lines or [])
    lines.append(
        "PR verify: the remote branch's deletion is no connector "
        "read's field — it is verified through gh, the fallback "
        "for what the connector's surface does not cover."
    )
    return Found(lines=lines, status=status, fields=fields)

