from __future__ import annotations
from pathlib import Path
from .complete_review import _deposit_executor
from .execute_review import execute_review


def flow_review(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow review``."""
    from ..found import _root

    root = _root(ctx)
    run_arg = str(getattr(ctx.args, "run", "") or "")
    if not run_arg:
        ctx.out.line(
            "flow review refused — no run was named: a "
            "review seats over a run's recorded diff. Name "
            "the run with --run (the run stands under "
            "flow-runs/<id>/)."
        )
        return "FAIL", {"error": "no-run", "state": "unverified"}
    task = str(getattr(ctx.args, "task", "") or "").strip()
    file_arg = str(getattr(ctx.args, "task_file", "") or "")
    if task and file_arg:
        ctx.out.line(
            "flow review refused — the task is named "
            "twice — name it once, with --task or "
            "--task-file"
        )
        return "FAIL", {"error": "no-task", "state": "unverified"}
    if file_arg:
        try:
            task = Path(file_arg).expanduser().read_text(
                encoding="utf-8-sig"
            ).strip()
        except (OSError, UnicodeDecodeError):
            ctx.out.line(
                f"flow review refused — the task file at "
                f"{file_arg} could not be read as UTF-8 "
                "text — name a readable file, or the task "
                "itself with --task"
            )
            return "FAIL", {"error": "no-task", "state": "unverified"}
    builder = str(getattr(ctx.args, "builder", "") or "").strip()
    verdict_arg = str(getattr(ctx.args, "verdict", "") or "")
    agent_executor = (
        _deposit_executor(verdict_arg) if verdict_arg else None
    )
    status, lines, fields, _record = execute_review(
        root,
        task=task or None,
        run_id=run_arg,
        builder_name=builder or None,
        agent_executor=agent_executor,
    )
    ctx.out.extend(lines)
    return status, fields
