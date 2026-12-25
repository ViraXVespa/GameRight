from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, _root
from ..botstatus import CONSTITUTION_REL, read_job_table
from .check import check_report
from .patterns import render_template


def emit_template(root: Path, job_id: str = "") -> Found:
    """The skeleton for one tree: the format, with ``job_id``
    stamped in when given — validated against the tree's own
    table first, in bot-status's refusal discipline."""
    if not root.is_dir():
        return _missing_root(root, "a tree to emit a cluster report for")
    jobs, problem = read_job_table(root)
    if problem:
        return Found(
            lines=[
                "the cluster report format is the constitution's, and "
                f"this tree's cannot be read: {problem}"
            ],
            status="FAIL",
            fields={"error": "job-table-unusable", "jobs": 0},
        )
    if job_id:
        table_ids = [j for j, _g, _t in jobs]
        if job_id not in table_ids:
            return Found(
                lines=[
                    f"job {job_id} does not stand in this tree's job "
                    f"table ({', '.join(table_ids)}) — the report's "
                    "Change field names a job the constitution "
                    "charters, so the skeleton is not stamped with "
                    "one it does not."
                ],
                status="FAIL",
                fields={"error": "unknown-job", "job": job_id},
            )
    return Found(
        lines=render_template(job_id),
        status="INFO",
        fields={"template": True, "job": job_id, "constitution": CONSTITUTION_REL},
    )


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def cluster_report_cmd(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    check = getattr(ctx.args, "check", None)
    if check:
        return _emit(ctx, check_report(root, Path(str(check)).expanduser()))
    return _emit(ctx, emit_template(root, job_id=str(getattr(ctx.args, "job", "") or "")))
