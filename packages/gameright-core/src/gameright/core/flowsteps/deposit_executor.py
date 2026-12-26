from __future__ import annotations
from pathlib import Path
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
    _language_text,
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
from .approach_name import STEP_SHAPES
from .run_agent_step import _DepositProblem
from .execute_step import execute_step


def _deposit_executor(shown_path: str, produced: str):
    """The CLI's agent executor: deposit the artefact file
    the agent session produced at the contracted path."""
    source = Path(shown_path).expanduser()

    def deposit(assignment: dict) -> None:
        try:
            data = source.read_bytes()
        except OSError as exc:
            raise _DepositProblem(
                f"the deposited {produced} at {shown_path} "
                f"could not be read ({exc.strerror or exc}) "
                f"— the {assignment['step']} step completes "
                f"on a {produced} file that stands"
            ) from exc
        target: Path = assignment["artefact_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    return deposit


def _run_step_handler(ctx, step_name: str) -> tuple[str, dict]:
    """The shared handler shape for the two step commands:
    the declaration, the experiment, the task, the deposit
    — then the runner."""
    shape = STEP_SHAPES[step_name]
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            f"flow {step_name}: no flow is declared for "
            "this tree — no --config named a declaration, "
            f"and design/flow.yaml does not stand in {root}. "
            f"There is no {step_name} step to run. Declare "
            "the tree's pipeline in design/flow.yaml first "
            "(flow check reads it), then run its steps."
        )
        return "FAIL", {"error": "no-declaration", "state": "unverified"}
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, f"flow {step_name}", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    run_arg = str(getattr(ctx.args, "run", "") or "")
    task, problem = _task(ctx, root, run_arg)
    if problem:
        ctx.out.line(f"flow {step_name} refused — {problem}")
        return "FAIL", {"error": "no-task", "state": "unverified"}
    deposit_arg = str(getattr(ctx.args, shape["deposit"], "") or "")
    agent_executor = (
        _deposit_executor(deposit_arg, shape["produces"])
        if deposit_arg else None
    )
    status, lines, fields, _record = execute_step(
        root,
        declaration,
        step_name=step_name,
        task=task,
        run_id=run_arg or None,
        experiment=experiment,
        agent_executor=agent_executor,
    )
    ctx.out.extend(lines)
    return status, fields


def flow_understand(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow understand``."""
    return _run_step_handler(ctx, "understand")


def flow_implement(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow implement``."""
    return _run_step_handler(ctx, "implement")
