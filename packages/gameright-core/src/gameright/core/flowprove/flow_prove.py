from __future__ import annotations
from ..flowcheck import (
    _declaration_path,
    _experiment,
    _refuse_experiment,
    language_ref,
    read_flow,
)
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_artefact_name,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _set_entry,
    _standing_entry,
    _step_entry,
    _task,
    _write_record,
    new_run_id,
    read_record,
    run_dir,
)
from ..found import _clip, _git, _rel, git_stand_down
from .execute_prove import execute_prove


def flow_prove(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow prove``."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow prove: no flow is declared for this "
            "tree — no --config named a declaration, and "
            f"design/flow.yaml does not stand in {root}. "
            "There is no prove step to run. Declare the "
            "tree's pipeline in design/flow.yaml first "
            "(flow check reads it), then run its steps."
        )
        return "FAIL", {"error": "no-declaration", "state": "unverified"}
    down = git_stand_down(
        root, "The flow prove",
        "the case runner's read of the tree's revisions — "
        "there is no git history to derive the affected "
        "cases from",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow prove", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    run_arg = str(getattr(ctx.args, "run", "") or "")
    task, problem = _task(ctx, root, run_arg)
    if problem:
        ctx.out.line(f"flow prove refused — {problem}")
        return "FAIL", {"error": "no-task", "state": "unverified"}
    timeout = int(getattr(ctx.args, "timeout", 120) or 120)
    status, lines, fields, _record = execute_prove(
        root,
        declaration,
        task=task,
        run_id=run_arg or None,
        experiment=experiment,
        registry=ctx.registry,
        timeout=timeout,
    )
    ctx.out.extend(lines)
    return status, fields
