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
from ..found import _clip, _rel
from .approach_name import STEP_SHAPES, _step_entry_in
from .admit_reentry import _admit_reentry, _refusal
from .input_lines import _input_lines


def _assignment_lines(
    root: Path, record: dict, step: dict, inputs: dict,
    artefact_rel: str, answers: dict | None = None,
) -> list[str]:
    """The awaiting step rendered: the assignment a driver
    agent acts on — its language's reference, the task, its
    inputs beside their states, the contracted artefact
    path, and the completing form. The language text itself
    stands in the record (and, for a bundled language,
    under doc skills)."""
    name = step["name"]
    shape = STEP_SHAPES[name]
    produced = shape["produces"]
    lines = [
        f"flow {name}: the {name} step is assigned — run "
        f"{record['run']} stands awaiting its {produced} "
        f"(tree {root})",
        f"  {name} — agent step, language "
        f"{language_ref(step)}: run the one {name} its "
        "language describes over the task and its inputs, "
        f"and deposit the {produced} at the contracted path.",
        f"  task: {_clip(record['task'], 240)}",
    ]
    if answers is not None:
        classes = ", ".join(answers.get("failed_classes") or [])
        lines.append(
            "  CORRECTIVE RE-ENTRY (attempt 2): this "
            "assignment is the run's one corrective edit, "
            "answering prove attempt 1's FAIL verdict"
            + (f" (failed classes: {classes})" if classes else "")
            + " — the failed verdicts stand among the "
            "inputs. Make the one correction inside the "
            "approach's scope; the task, the approach and "
            "the packet may not be rewritten. There is no "
            "second re-entry: if prove fails again, the "
            "run is done."
        )
    lines.extend([
        *_input_lines(inputs),
        f"  {produced} artefact: {artefact_rel} — the step "
        f"completes when a non-empty {produced} stands there.",
        f"  complete it with: gameright flow {name} --run "
        f"{record['run']} --{shape['deposit']} <the "
        f"{produced} file>",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the assignment and the language text stand in "
        "the record.",
    ])
    return lines


def _standing_attempt(record, task, run_id, plan_entry, step, step_name, attempt):
    if record is not None:
        if record.get("task") != task:
            return ("return", _refusal(
                [
                    f"flow {step_name} refused — run {run_id} "
                    "stands for a different task than the one "
                    "named: a run is one task's run. Name the "
                    "run's task, or start a new run for this "
                    "one."
                ],
                {"state": "unverified", "error": "task-mismatch",
                 "step": step_name, "run": run_id},
            ))
        existing = _step_entry_in(record, step_name)
        if existing is not None and existing["state"] == "awaiting":
            attempt = _attempt_of(existing)
            if existing.get("language") != language_ref(step):
                return ("return", _refusal(
                    [
                        f"flow {step_name} refused — run "
                        f"{run_id} stands awaiting its "
                        f"{step_name} under language "
                        f"{existing.get('language')!r}, and "
                        "the declaration now resolves "
                        f"{language_ref(step)!r}: the run was "
                        "assigned under the language it "
                        "names. Complete it under that "
                        "language, or start a new run."
                    ],
                    {"state": "unverified",
                     "error": "language-changed",
                     "step": step_name, "run": run_id},
                ))
        elif (
            existing is not None
            and step_name == "implement"
            and not plan_entry["skipped"]
        ):
            admitted, refusal = _admit_reentry(
                record, existing, step_name, run_id
            )
            if refusal is not None:
                return ("return", refusal)
            attempt = 2
        elif existing is not None:
            return ("return", _refusal(
                [
                    f"flow {step_name} refused — run {run_id} "
                    f"already records its {step_name} as "
                    f"{existing['state']}: a step in a "
                    "terminal state is not re-run under the "
                    "same run. Start a new run to run it again."
                ],
                {"state": "unverified", "error": "already-recorded",
                 "step": step_name, "run": run_id},
            ))
    return ("ok", attempt)
