from __future__ import annotations
import hashlib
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
from .approach_name import STEP_SHAPES, _inputs_summary
from .assignment_lines import _assignment_lines
from .input_lines import _correction_of, _input_lines, _seal_correction
from .admit_reentry import _fail_step, _refusal


def _run_agent_step(
    root: Path,
    record: dict,
    step: dict,
    task: str,
    moment: datetime,
    existing: dict | None,
    inputs: dict,
    agent_executor,
    attempt: int = 1,
    steps: list | None = None,
) -> tuple[str, list[str], dict, dict]:
    name = step["name"]
    shape = STEP_SHAPES[name]
    produced = shape["produces"]
    run_id = record["run"]
    artefact_path = run_dir(root, run_id) / _attempt_artefact_name(
        shape["file"], attempt
    )
    artefact_rel = _rel(root, artefact_path)
    correction = _correction_of(record) if attempt >= 2 else None
    answers = correction.get("answers") if correction else None
    reentry_marker = None
    if answers is not None:
        answered = answers.get("verdicts") or {}
        reentry_marker = {
            "answers": {
                "path": answered.get("path"),
                "sha256": answered.get("sha256"),
            }
        }
    if (
        existing is not None
        and existing["state"] == "awaiting"
        and _attempt_of(existing) == attempt
        and agent_executor is None
    ):
        return "INFO", _assignment_lines(
            root, record, step, inputs, artefact_rel, answers
        ), {
            "state": "awaiting", "run": run_id, "step": name,
            "language": language_ref(step),
        }, record
    language_text, problem = _language_text(root, step, steps)
    if problem:
        return _fail_step(
            root, record, step, moment, problem, inputs,
            attempt=attempt,
        )
    assignment = {
        "task": task,
        "step": name,
        "language": language_ref(step),
        "language_text": language_text,
        "inputs": {
            artefact: {
                "state": state,
                "path": info.get("path"),
                "text": info.get("text"),
            }
            for artefact, (state, info) in inputs.items()
        },
        "artefact": artefact_rel,
        "artefact_path": artefact_path,
        "run": run_id,
        "root": root,
        "attempt": attempt,
    }
    if answers is not None:
        assignment["reentry"] = {"answers": answers}
    if agent_executor is None:
        extra = {
            "assignment": {
                "language": language_ref(step),
                "language_text": language_text,
                "artefact": artefact_rel,
                "inputs": _inputs_summary(inputs),
            },
            "inputs": _inputs_summary(inputs),
        }
        if reentry_marker is not None:
            extra["reentry"] = reentry_marker
        _set_entry(
            record,
            _step_entry(
                step, "agent", "awaiting", moment,
                "the assignment stands: the task, the "
                "step's language and its resolved inputs "
                "are recorded here, and the "
                f"{produced} artefact is owed at "
                f"{artefact_rel}",
                {},
                extra,
                attempt=attempt,
            ),
        )
        write_problem = _write_record(root, record)
        if write_problem:
            return _refusal(
                [f"flow {name}: FAIL — {write_problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "step": name, "run": run_id},
            )
        return "INFO", _assignment_lines(
            root, record, step, inputs, artefact_rel, answers
        ), {
            "state": "awaiting", "run": run_id, "step": name,
            "language": language_ref(step),
        }, record
    failure = ""
    try:
        artefact_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        failure = (
            f"the run's home ({_rel(root, artefact_path.parent)}) "
            f"cannot be created: {exc.strerror or exc}"
        )
    if not failure:
        try:
            agent_executor(assignment)
        except Exception as exc:  # the session is another agent's work
            failure = _clip(str(exc), 200) or type(exc).__name__
    data = b""
    if not failure:
        if not artefact_path.is_file():
            failure = (
                f"the agent session produced no {produced} "
                f"artefact at {artefact_rel} — the step's "
                f"contract is a {produced} standing at that "
                f"path; a {name} that deposits nothing has "
                f"not {shape['past']}"
            )
        else:
            data = artefact_path.read_bytes()
            if not data.strip():
                failure = (
                    f"the {produced} artefact at "
                    f"{artefact_rel} is empty — an empty "
                    f"{produced} satisfies the step's "
                    "contract for nothing"
                )
    if failure:
        return _fail_step(
            root, record, step, moment, failure, inputs,
            attempt=attempt,
        )
    digest = hashlib.sha256(data).hexdigest()
    artefacts = {
        produced: {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        }
    }
    done_extra: dict = {"inputs": _inputs_summary(inputs)}
    if reentry_marker is not None:
        done_extra["reentry"] = reentry_marker
    _set_entry(
        record,
        _step_entry(
            step, "agent", "done", moment,
            f"the agent session's {produced} stands at "
            "the contracted path and satisfies the step's "
            "contract (present, non-empty)",
            artefacts,
            done_extra,
            attempt=attempt,
        ),
    )
    if attempt >= 2 and name == "implement":
        _seal_correction(
            root, record, data.decode("utf-8", errors="replace")
        )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow {name}: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "step": name, "run": run_id},
        )
    headline = (
        f"flow {name}: PASS — the {name} step ran its "
        f"agent form (run {run_id}, tree {root})"
    )
    if attempt >= 2:
        headline += (
            " on its second attempt — the corrective "
            "re-entry answering prove attempt 1's FAIL "
            "verdict"
        )
    lines = [
        headline,
        f"  language: {language_ref(step)}",
        *_input_lines(inputs),
        f"  {produced}: {artefact_rel} ({len(data)} bytes, "
        f"sha256 {digest})",
        f"record: {_rel(root, _record_path(root, run_id))} "
        f"— the {produced} stands as the run's {produced} "
        "artefact for the steps that need it.",
    ]
    fields: dict = {
        "state": "done", "run": run_id, "step": name,
        "language": language_ref(step), produced: artefact_rel,
        "sha256": digest, "bytes": len(data),
    }
    if attempt >= 2:
        fields["attempt"] = attempt
    return "PASS", lines, fields, record


class _DepositProblem(Exception):
    """The deposit could not be made; its words are the
    failed step's detail."""
