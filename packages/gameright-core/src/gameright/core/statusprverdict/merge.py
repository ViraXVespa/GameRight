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


from .closed import _closed_unmerged
from .conjunction import _conjunction
from .halves import _check_half, _mergeability_half


def merge_verdict(kept: list[dict], pr: dict | None,
                  scan_lines=None, scan_fields=None,
                  contests=None, losses=None) -> Found:
    losses = list(losses or [])
    if pr is not None and pr["state"] == "closed":
        return _closed_unmerged(
            kept, pr, scan_lines, scan_fields, contests, losses,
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
    check_state = _check_half(
        kept, pr, contests, losses, lines, settled, outstanding, failing,
    )
    mergeable = _mergeability_half(pr, lines)
    # The body-scan section (issue #787).
    lines.extend(scan_lines or [])
    state, status = _conjunction(check_state, mergeable, losses, lines)
    fields.update(scan_fields or {})
    fields["state"] = state
    fields["checks"] = check_state
    fields["mergeability"] = mergeable
    return Found(lines=lines, status=status, fields=fields)
