from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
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
from .input_lines import _correction_of, _unseal_correction
from .approach_name import _inputs_summary, _step_entry_in


def _admit_reentry(
    record: dict, existing: dict, step_name: str, run_id: str | None
) -> tuple[bool, tuple | None]:
    """(admitted, refusal): whether a terminal implement
    entry opens the run's one corrective re-entry. The
    trigger is a verdict — the standing prove entry done
    with outcome FAIL over a diff that stood — and the
    bound is one. Every other state refuses, its words
    naming why no re-entry stands open."""
    def refuse(text: str) -> tuple[bool, tuple]:
        return False, _refusal(
            [f"flow {step_name} refused — {text}"],
            {"state": "unverified", "error": "already-recorded",
             "step": step_name, "run": run_id},
        )

    correction = _correction_of(record)
    if correction is not None:
        return refuse(
            f"run {run_id}'s one corrective edit already "
            f"stands in the record (state: "
            f"{correction.get('state')}): the bound is "
            "one — a run gets one corrective edit, and no "
            "second re-entry opens. Start a new run to "
            "implement again."
        )
    if existing["state"] != "done" or _attempt_of(existing) != 1:
        return refuse(
            f"run {run_id} already records its "
            f"{step_name} as {existing['state']}: a step "
            "in a terminal state is not re-run under the "
            "same run, and the corrective edit answers a "
            "prove verdict on a completed implement — this "
            "run's implement never completed. Start a new "
            "run to run it again."
        )
    prove = _step_entry_in(record, "prove")
    if prove is None:
        return refuse(
            f"run {run_id} already records its implement "
            "as done, and no re-entry stands open: the "
            "run's prove step has not run, and the "
            "corrective edit answers a failed prove "
            f"verdict — run prove first (gameright flow "
            f"prove --run {run_id}); if its verdict is "
            "FAIL, this command opens the re-entry."
        )
    if prove["state"] != "done":
        return refuse(
            f"run {run_id} already records its implement "
            f"as done, and the prove step stands "
            f"{prove['state']} in the record: a step's "
            "harness state is not a verdict, and the "
            "corrective edit answers a verdict. Start a "
            "new run to run the pipeline again."
        )
    outcome = prove.get("outcome")
    if outcome == "PASS":
        return refuse(
            f"run {run_id} already records its implement "
            "as done, and the prove verdict stands PASS: "
            "there is no failed verdict to answer, and no "
            "re-entry opens. Start a new run to implement "
            "again."
        )
    if outcome != "FAIL":
        return refuse(
            f"run {run_id} already records its implement "
            f"as done, and the prove verdict stands "
            f"{outcome}: nothing was judged, so there is "
            "no failed verdict to answer, and no re-entry "
            "opens. Start a new run to implement again."
        )
    diff_input = (prove.get("inputs") or {}).get("diff") or {}
    if diff_input.get("state") != "stands":
        return refuse(
            f"run {run_id} already records its implement "
            "as done, and the failed prove verdict judged "
            "no implement diff (its diff input stood as "
            f"{diff_input.get('state', 'not owed')} — a "
            "baseline capture over the unchanged tree): "
            "it answers to no implement attempt, so there "
            "is nothing to re-enter. Start a new run to "
            "implement again."
        )
    return True, None


def _refusal(lines: list[str], fields: dict) -> tuple[str, list[str], dict, None]:
    return "FAIL", lines, fields, None


def _fail_step(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    problem: str,
    inputs: dict | None = None,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    """Record a failed step and render it: a step that
    cannot complete is a failed step in the record — never
    a fabricated artefact, never a silent pass. A failed
    re-entered implement completes the run's correction
    as unsealed: no edit stands."""
    name = step["name"]
    extra = {"inputs": _inputs_summary(inputs)} if inputs else None
    _set_entry(
        record,
        _step_entry(
            step, "agent", "failed", moment, problem, None, extra,
            attempt=attempt,
        ),
    )
    if name == "implement" and attempt >= 2:
        _unseal_correction(record, problem)
    write_problem = _write_record(root, record)
    lines = [
        f"flow {name}: FAIL — the {name} step could not "
        f"complete (run {record['run']}, tree {root})",
        f"  {name} — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "step; no artefact was fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"], "step": name,
        "error": "step-incomplete",
    }, record
