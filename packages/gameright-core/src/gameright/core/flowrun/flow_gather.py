from __future__ import annotations
from ..flowcheck import (
    _declaration_path,
    _experiment,
    _language_homes,
    _refuse_experiment,
    language_ref,
    read_flow,
)
from .run_agent import _deposit_executor, _task
from .execute_gather import execute_gather


def flow_gather(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow gather``."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow gather: no flow is declared for this "
            "tree — no --config named a declaration, and "
            f"design/flow.yaml does not stand in {root}. "
            "There is no gather step to run. Declare the "
            "tree's pipeline in design/flow.yaml first "
            "(flow check reads it), then run its gather."
        )
        return "FAIL", {"error": "no-declaration", "state": "unverified"}
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow gather", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    run_arg = str(getattr(ctx.args, "run", "") or "")
    task, problem = _task(ctx, root, run_arg)
    if problem:
        ctx.out.line(f"flow gather refused — {problem}")
        return "FAIL", {"error": "no-task", "state": "unverified"}
    packet_arg = str(getattr(ctx.args, "packet", "") or "")
    agent_executor = _deposit_executor(packet_arg) if packet_arg else None
    status, lines, fields, _record = execute_gather(
        root,
        declaration,
        task=task,
        run_id=run_arg or None,
        experiment=experiment,
        registry=ctx.registry,
        agent_executor=agent_executor,
    )
    ctx.out.extend(lines)
    return status, fields
