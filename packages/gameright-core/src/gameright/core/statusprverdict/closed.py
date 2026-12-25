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




def _closed_unmerged(
    kept: list[dict], pr: dict, scan_lines, scan_fields,
    contests, losses: list,
) -> Found:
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
