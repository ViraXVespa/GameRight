from __future__ import annotations
from ..found import Found
from ..watchverdict import GREEN_CONCLUSIONS
from .loss import _describe, _describe_loss, _loss_line


_GREEN = GREEN_CONCLUSIONS


# GitHub's mergeable_state words that carry no
# conflict (the watch verdict's clean set, minus
# draft: a draft is the author's own hold, and a
# merge gate names it rather than passing it).
_MERGEABLE_STATES = ("clean", "unstable", "behind", "blocked", "has_hooks")




def _check_half(
    kept: list[dict], pr: dict | None, contests, losses: list,
    lines: list[str], settled: list[dict], outstanding: list[dict],
    failing: list[dict],
) -> str:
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
    return check_state


def _mergeability_half(
    pr: dict | None, lines: list[str],
) -> str:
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
    return mergeable
