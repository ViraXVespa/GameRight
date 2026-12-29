from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _git,
    _missing_root,
    _root,
    _walk,
    parse_routes,
    task_owners,
)
from .read import ITEMS_SHOWN, JobMeasure, STATE_REL, _head, _read_state, read_job_table
from .measurerelocate import _MEASURERS
from .line import _Tree, _wake_line, _write_state
from .measurequeue import _measure_task_queue


def bot_status(root: Path, *, dry_run: bool = False) -> Found:
    """The Maintenance's standing worklist for one tree: the wake
    line, the next job routed by the tree's own job table, and
    every job's measured punch list."""
    if not root.is_dir():
        return _missing_root(root, "a tree to report bot status for")
    jobs, problem = read_job_table(root)
    if problem:
        return Found(
            lines=[problem],
            status="FAIL",
            fields={"error": "job-table-unusable", "jobs": 0},
        )
    head, branch = _head(root)
    state = _read_state(root)
    tree = _Tree(root)
    measures: dict[str, JobMeasure] = {}
    for job_id, _goal, _tools in jobs:
        measurer = _MEASURERS.get(job_id)
        if measurer is None:
            measures[job_id] = JobMeasure(
                "unmeasured",
                "this tool wires no measurement for this job yet — "
                "the job is the constitution's, the gap is the tool's",
            )
        else:
            measures[job_id] = measurer(tree)

    queue = _measure_task_queue(root)
    next_id = next(
        (job_id for job_id, _g, _t in jobs if measures[job_id].state == "items"),
        "",
    )
    goals = {job_id: goal for job_id, goal, _t in jobs}
    lines = [f"bot-status: {root}"]
    lines.append(_wake_line(root, head, state, dry_run=dry_run))
    if next_id:
        lines.append(
            f"next job: {next_id} — one job, one change, on a branch "
            f"named maintenance/{next_id}, then stop and report"
        )
        lines.append(f"  goal: {goals[next_id]}")
        lines.append(f"  first item: {measures[next_id].items[0]}")
    else:
        unmeasured = sum(1 for m in measures.values() if m.state == "unmeasured")
        if unmeasured or queue.state == "unmeasured":
            reasons = []
            if unmeasured:
                reasons.append(
                    f"{unmeasured} job(s) could not be measured here "
                    "(named below)"
                )
            if queue.state == "unmeasured":
                reasons.append("the task queue could not be read here (named below)")
            lines.append(
                "next job: none — no measured job has work standing; "
                + "; ".join(reasons)
                + ", so the tree is not certified quiet"
            )
        elif queue.state == "open":
            lines.append(
                "next job: none — every job's list is empty, but the "
                "task queue below stands open: handed-over work is "
                "still standing in this tree."
            )
        else:
            lines.append(
                "next job: none — every job's list is empty. A quiet "
                "tree is a result, not a reason to invent work."
            )
    lines.append(f"task queue: {queue.headline}")
    for item in queue.items[:ITEMS_SHOWN]:
        lines.append(f"  {item}")
    if len(queue.items) > ITEMS_SHOWN:
        lines.append(
            f"  ... and {len(queue.items) - ITEMS_SHOWN} more "
            "(`gameright doc task list` names them all)"
        )
    for job_id, _goal, _tools in jobs:
        measure = measures[job_id]
        if measure.state == "unmeasured":
            lines.append(f"{job_id}: not measured — {measure.headline}")
            continue
        if measure.state == "error":
            lines.append(f"{job_id}: MEASUREMENT FAILED — {measure.headline}")
            continue
        lines.append(f"{job_id}: {measure.headline}")
        for item in measure.items[:ITEMS_SHOWN]:
            lines.append(f"  {item}")
        if len(measure.items) > ITEMS_SHOWN:
            lines.append(
                f"  ... and {len(measure.items) - ITEMS_SHOWN} more "
                "(the job's own check names them all)"
            )
    fields: dict = {
        "jobs": len(jobs),
        "with_items": sum(1 for m in measures.values() if m.state == "items"),
        "unmeasured": sum(1 for m in measures.values() if m.state == "unmeasured"),
        "items": sum(len(m.items) for m in measures.values()),
        "next_job": next_id,
        "tasks": len(queue.items),
        "task_queue": queue.state,
        "head": head[:12] if head else "",
        "state": STATE_REL,
    }
    if any(m.state == "error" for m in measures.values()):
        status = "FAIL"
    elif next_id or fields["unmeasured"] or queue.state in ("open", "unmeasured"):
        status = "INFO"
    else:
        status = "PASS"
    if head and not dry_run:
        write_problem = _write_state(root, head, branch)
        if write_problem:
            lines.append(write_problem)
            fields["state"] = "write-failed"
    if dry_run:
        fields["state"] = "dry-run"
    return Found(lines=lines, status=status, fields=fields)


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def bot_status_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        bot_status(
            _root(ctx),
            dry_run=bool(getattr(ctx.args, "dry_run", False)),
        ),
    )
