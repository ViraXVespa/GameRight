from __future__ import annotations
from datetime import datetime, timezone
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
from ..found import _clip, _rel
from ..statuspacket import _iso
from .approach_name import STEP_SHAPES, _resolve_input, _resolve_inputs, _step_entry_in
from .input_lines import _correction_of, _open_correction
from .admit_reentry import _fail_step, _refusal
from .run_agent_step import _run_agent_step
from .assignment_lines import _standing_attempt


def execute_step(
    root: Path,
    declaration: Path,
    *,
    step_name: str,
    task: str,
    run_id: str | None = None,
    moment: datetime | None = None,
    experiment: tuple | None = None,
    agent_executor=None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): run the declared
    understand or implement step once, writing the run
    record. ``agent_executor`` is the session seam: a
    callable taking the assignment (a dict naming the
    task, the language text, the resolved inputs with
    their texts, and the artefact path) and doing the
    session's half — depositing the artefact at the
    contracted path. The CLI's executor is the
    --approach/--diff deposit; the tests inject stubs."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    shape = STEP_SHAPES[step_name]
    produced = shape["produces"]
    shown = _clip(str(declaration), 160)
    found, detail = read_flow(declaration, root, moment, experiment)
    if found.status == "FAIL":
        return "FAIL", list(found.lines), dict(found.fields), None
    steps = detail["steps"]
    by_name = {step["name"]: step for step in steps}
    step = by_name.get(step_name)
    if step is None:
        return _refusal(
            [
                f"flow {step_name} refused — the declaration "
                f"at {shown} declares no step named "
                f"{step_name!r}, so there is no "
                f"{step_name[0].upper() + step_name[1:]} step "
                "to run. Declare it in the shipped form "
                "(kind: agent, with its language — "
                "flow-understand / flow-implement in the "
                "bundled store), or run the pipeline's steps "
                "by their own programmes."
            ],
            {"state": "unverified", "error": f"no-{step_name}-step",
             "step": step_name, "declaration": shown},
        )
    plan_entry = next(
        entry for entry in detail["plan"] if entry["step"]["name"] == step_name
    )
    if run_id is not None and not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                f"flow {step_name} refused — run id "
                f"{run_id!r} is not a plain name (letters, "
                "digits, dashes, dots, underscores, opening "
                "with a letter or digit): a run id names a "
                "directory under flow-runs/, and nothing else."
            ],
            {"state": "unverified", "error": "bad-run-id",
             "step": step_name},
        )
    record: dict | None = None
    existing: dict | None = None
    attempt = 1
    if run_id is not None:
        record, problem = read_record(root, run_id)
        if problem:
            return _refusal(
                [f"flow {step_name} refused — {problem}"],
                {"state": "unverified", "error": "record-unreadable",
                 "step": step_name, "run": run_id},
            )
    _kind, _r0 = _standing_attempt(record, task, run_id, plan_entry, step, step_name, attempt)
    if _kind == "return":
        return _r0
    attempt = _r0
    if not plan_entry["skipped"] and step["kind"] != "agent":
        form = (
            f"a harness step with impl {step['impl']!r}"
            if step["kind"] == "harness"
            else f"a {step['kind']} step"
        )
        return _refusal(
            [
                f"flow {step_name} refused — the {step_name} "
                f"step at {shown} is declared as {form}, "
                "which is not the agent form the design "
                "gives this step (kind: agent, driven by "
                "its language). The declaration is coherent "
                "— flow check passes it — but the core "
                "ships its runner for the agent form alone, "
                "and a step the harness cannot run is not "
                "run by invention."
            ],
            {"state": "unverified", "error": "no-runner-for-form",
             "step": step_name, "declaration": shown},
        )
    inputs: dict = {}
    missing = ""
    if not plan_entry["skipped"]:
        inputs, missing, block = _resolve_inputs(
            root, record, steps, plan_entry, step
        )
        if block:
            return _refusal(
                [f"flow {step_name} refused — {block}"],
                {"state": "unverified", "error": "input-not-standing",
                 "step": step_name, "run": run_id},
            )
    if record is None:
        run_id = run_id or new_run_id(root, moment)
        record = {
            "run": run_id,
            "declaration": shown,
            "tree": str(root),
            "task": task,
            "started": _iso(moment),
            "steps": [],
        }
    if attempt >= 2:
        # The corrective re-entry (issue #611): the edit
        # opens as its own act in the record, and the
        # failed verdicts join the step's declared inputs
        # as a named additional input — the session sees
        # exactly what failed.
        prove_entry = _step_entry_in(record, "prove")
        if _correction_of(record) is None and prove_entry is not None:
            _open_correction(record, prove_entry, moment)
        v_state, v_info, v_block = _resolve_input(
            root, record, "verdicts", "prove"
        )
        if v_block:
            return _refusal(
                [f"flow {step_name} refused — {v_block}"],
                {"state": "unverified", "error": "input-not-standing",
                 "step": step_name, "run": run_id},
            )
        if v_state == "missing":
            missing = "verdicts"
        inputs["verdicts"] = (v_state, v_info)
    if missing:
        return _fail_step(
            root, record, step, moment,
            f"the {missing} artefact the record seals for "
            f"this step's input does not stand in the tree "
            "any more — the record and the tree disagree, "
            "and the step does not run on a vanished input",
            inputs, attempt=attempt,
        )
    if plan_entry["skipped"]:
        detail_text = f"the declaration disables the {step_name} step"
        if step["why"]:
            detail_text += f" — why: {step['why']}"
        detail_text += (
            f"; the {produced} stands as a recorded absence "
            "for the steps that need it"
        )
        _set_entry(
            record,
            _step_entry(step, None, "skipped", moment, detail_text),
        )
        problem = _write_record(root, record)
        if problem:
            return _refusal(
                [f"flow {step_name}: FAIL — {problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "step": step_name, "run": run_id},
            )
        lines = [
            f"flow {step_name}: the {step_name} step is "
            f"SKIPPED in the declaration at {shown} — it "
            f"does not run, and the skip stands in the run "
            f"record (run {run_id}, tree {root})",
            f"  {step_name} — SKIPPED (enabled: false)"
            + (f" — why: {step['why']}" if step["why"] else ""),
            f"record: {_rel(root, _record_path(root, run_id))} "
            f"— the {produced} stands as a recorded absence "
            "for the steps that need it.",
        ]
        return "PASS", lines, {
            "state": "skipped", "run": run_id, "step": step_name,
            "declaration": shown,
        }, record
    return _run_agent_step(
        root, record, step, task, moment, existing, inputs,
        agent_executor, attempt=attempt, steps=steps,
    )
