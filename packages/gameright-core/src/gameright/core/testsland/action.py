"""The command surface for the split test files' allocation:
``gameright prove tests land`` and ``gameright prove tests next``
(GR #2424)."""
from __future__ import annotations

from ..found import _root
from .merged import TestsLandError, land_merged
from .plan import plan_assignments


def _step_line(root, step) -> str:
    follows = sum(step.rekeys.values())
    return (
        f"{step.family}: {step.old_path.name} takes {step.number} "
        f"({step.new_path.name}) — {follows} references follow"
    )


def tests(ctx) -> tuple[str, dict]:
    """Handler for ``gameright prove tests``: land / next."""
    action = str(getattr(ctx.args, "action", "") or "")
    root = _root(ctx)

    if action == "next":
        plan = plan_assignments(root)
        for problem in plan.problems:
            ctx.out.line(problem)
        if plan.problems:
            return "FAIL", {"action": "next"}
        if not plan.steps:
            ctx.out.line(
                "no working files stand: no split part awaits its number"
            )
            return "INFO", {"action": "next", "working": 0}
        for step in plan.steps:
            ctx.out.line(_step_line(root, step))
        return "INFO", {"action": "next", "working": len(plan.steps)}

    # action == "land"
    if not bool(getattr(ctx.args, "merged", False)):
        ctx.out.line(
            "land needs --merged: the assignment runs as the merge "
            "act, on the merged tree — a number read off a branch's "
            "base can be taken again by a landing that slips in "
            "between, which is the coupling the working name retires"
        )
        return "FAIL", {"action": "land"}
    dry_run = bool(getattr(ctx.args, "dry_run", False))
    try:
        outcome = land_merged(root, dry_run=dry_run)
    except TestsLandError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "land", "merged": "yes"}
    plan = outcome.plan
    if not plan.steps:
        ctx.out.line(
            "no working files stand: the merge act assigns nothing"
        )
        return "PASS", {"action": "land", "merged": "yes", "assigned": 0}
    for step in plan.steps:
        ctx.out.line(_step_line(root, step))
    if outcome.dry_run:
        ctx.out.line("dry run: nothing written")
    return "PASS", {
        "action": "land",
        "merged": "yes",
        "assigned": len(plan.steps),
        "committed": "yes" if outcome.committed else "no",
    }
