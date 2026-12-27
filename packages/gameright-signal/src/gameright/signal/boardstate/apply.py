from __future__ import annotations
from .vocabulary import BoardPlan
from .reconcile import flag_record, flag_standing, reconcile_record


def apply_plan(plan: BoardPlan, hand) -> list[str]:
    """Apply a plan through a board hand — an object with
    ``remove_label(repo, number, label)`` and ``comment(repo,
    number, body)``. The reconcile set is acted; flags are
    posted unless their fingerprint already stands on the
    face. Every flag posts: the faces carry every flag.
    Returns the acts' report lines."""
    lines: list[str] = []
    for act in plan.reconcile:
        hand.remove_label(act.issue.repo, act.issue.number, "blocked")
        hand.comment(act.issue.repo, act.issue.number, reconcile_record(act))
        lines.append(f"applied: {act.issue.ref} — `blocked` removed, the act recorded on its face")
    for flag in plan.flags:
        if flag_standing(flag.issue, flag):
            lines.append(f"flag already standing: {flag.issue.ref} [{flag.form}]")
            continue
        hand.comment(flag.issue.repo, flag.issue.number, flag_record(flag))
        lines.append(f"flag posted: {flag.issue.ref} [{flag.form}]")
    return lines
