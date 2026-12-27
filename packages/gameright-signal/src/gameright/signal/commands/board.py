from __future__ import annotations
import time
from gameright.core.found import Found
from ..boardstate import (
    BlockerRef, apply_plan, plan_lines, read_board, reconcile_board,
)
from ..census import run_census
from ..sources_live import GhBoardActs, GhGitHubSource
from .common import _emit, _split


def census_cmd(ctx) -> tuple[str, dict]:
    repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(lines=["name the repos to census (--repos owner/repo,...)"],
                                status="FAIL", fields={"ok": False}))
    source = GhGitHubSource(repos)
    results = run_census(source, repos)
    lines = ["# Lost-waits census (the reconciler's standing measurement)"]
    total_lost = 0
    for repo, data in results.items():
        total_lost += data["lost"]
        lines.append(f"{repo}: {data['lost']} lost of {data['open']} open ({data['carried']} carried)")
        for number, why in data["lost_detail"].items():
            lines.append(f"  #{number}: {why}")
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"lost_total": total_lost, "repos": len(repos)}))


def board_reconcile_cmd(ctx) -> tuple[str, dict]:
    """One run of the board-state reconciler (issue #1140): read
    the named repos' boards, compute the reconcile set and the
    flag set, and report them. Under --apply the reconcile set
    is acted and the flags posted — the separate, stated
    act boardstate/ states."""
    repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(lines=["name the repos to reconcile (--repos owner/repo,...)"],
                                status="FAIL", fields={"ok": False}))
    grace_hours = getattr(ctx.args, "grace_hours", None)
    grace = (float(grace_hours) if grace_hours is not None else 24.0) * 3600.0
    acts = GhBoardActs()

    def blocked_by_of(repo: str, number: int):
        try:
            return tuple(BlockerRef(n, s) for n, s in acts.blocked_by(repo, number))
        except Exception:
            return None  # an unread reading for this one issue, never a guessed empty

    def parent_of(repo: str, number: int):
        try:
            return acts.parent(repo, number)
        except Exception:
            return None  # an unread parent: the grouping axis claims no parentage

    def door_of(repo: str, record):
        try:
            return acts.door_reading(repo, record)
        except Exception:
            return None  # an unread door read: the grouping axis judges no door fact

    try:
        issues = read_board(GhGitHubSource(repos), blocked_by_of, repos,
                            parent_of, door_of)
    except Exception as exc:  # a board that cannot be read is a named unknown, never a zero
        return _emit(ctx, Found(lines=[f"a board read failed: {exc}"],
                                status="FAIL", fields={"ok": False}))
    plan = reconcile_board(issues, time.time(), grace)
    lines = plan_lines(plan)
    for repo in repos:
        note = acts.map_notes.get(repo)
        if note:
            lines.append(f"the grouping axis's door read did not stand "
                         f"for {repo}: {note}")
    fields = {
        "reconciled": len(plan.reconcile), "flagged": len(plan.flags),
        "standing": len(plan.standing), "skipped": len(plan.skipped),
        "applied": False,
    }
    if getattr(ctx.args, "apply", False):
        lines.extend(apply_plan(plan, acts))
        fields["applied"] = True
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))
