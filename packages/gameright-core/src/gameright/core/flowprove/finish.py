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
from ..flowsteps import _input_lines, _inputs_summary, _resolve_input
from ..found import _clip, _git, _rel, git_stand_down
from .verdicts_name import VERDICTS_NAME, _fail_step, _refusal, _verdicts_text


def _finish(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    *,
    binding: str,
    change_line: str,
    case_lines: list[str],
    coverage_line: str,
    zeros: dict,
    outcome: str,
    counts: dict,
    failed_classes: list[str],
    extra_lines: list[str] | None = None,
    attempt: int = 1,
    detail_suffix: str = "",
    extra_fields: dict | None = None,
) -> tuple[str, list[str], dict, dict]:
    """Seal the verdicts artefact and the record entry:
    the step ran its binding, and the outcome word is the
    run's prove verdict — PASS, FAIL (with its classes),
    or UNPROVED. A rerun (attempt 2, the corrective
    edit's) seals its own artefact beside attempt 1's and
    carries the reentry stated form: the attempt-1
    verdicts artefact it answers. ``detail_suffix`` and
    ``extra_fields`` are the composition seams: a binding
    whose verdict composes halves (the interim binding's
    landing finish) appends its halves' standing to the
    entry's detail and record beside the outcome, in its
    own words."""
    run_id = record["run"]
    text = _verdicts_text(
        record, binding, change_line, case_lines, coverage_line,
        outcome, attempt=attempt,
    )
    data = text.encode("utf-8")
    artefact_path = run_dir(root, run_id) / _attempt_artefact_name(
        VERDICTS_NAME, attempt
    )
    try:
        artefact_path.parent.mkdir(parents=True, exist_ok=True)
        artefact_path.write_bytes(data)
    except OSError as exc:
        return _fail_step(
            root, record, step, moment,
            f"the verdicts artefact ({_rel(root, artefact_path)}) "
            f"cannot be written: {exc.strerror or exc}",
            inputs, attempt=attempt,
        )
    digest = hashlib.sha256(data).hexdigest()
    artefact_rel = _rel(root, artefact_path)
    artefacts = {
        "verdicts": {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        }
    }
    detail = (
        f"binding {binding}: {counts['run']} case(s) run, "
        f"{counts['skipped']} recorded skipped — outcome "
        f"{outcome}"
    )
    if detail_suffix:
        detail += detail_suffix
    if failed_classes:
        detail += f" (failed classes: {', '.join(failed_classes)})"
    if attempt >= 2 and outcome == "FAIL":
        detail += (
            "; the run's one corrective edit is spent — "
            "this failure is terminal for the run"
        )
    extra = {
        "inputs": _inputs_summary(inputs),
        "binding": binding,
        "outcome": outcome,
        "cases": counts,
    }
    if extra_fields:
        extra.update(extra_fields)
    if zeros:
        extra["coverage"] = zeros
    if failed_classes:
        extra["failed_classes"] = failed_classes
    if attempt >= 2:
        first = next(
            (
                item for item in record["steps"]
                if item.get("step") == "prove" and _attempt_of(item) == 1
            ),
            None,
        )
        first_verdicts = (
            (first.get("artefacts") or {}).get("verdicts")
            if first else None
        )
        if first_verdicts:
            extra["reentry"] = {
                "answers": {
                    "path": first_verdicts["path"],
                    "sha256": first_verdicts["sha256"],
                }
            }
    _set_entry(
        record,
        _step_entry(
            step, binding, "done", moment, detail, artefacts, extra,
            attempt=attempt,
        ),
    )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow prove: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "step": "prove", "run": run_id},
        )
    status = (
        "PASS" if outcome == "PASS"
        else "FAIL" if outcome == "FAIL"
        else "INFO"
    )
    headline = {
        "PASS": "the prove step ran and its cases stand proved",
        "FAIL": "the prove step ran and its verdict is FAIL",
        "UNPROVED": "the prove step ran and the run stands unproved",
    }[outcome]
    if attempt >= 2:
        headline += " on its second attempt (the corrective edit's rerun)"
    lines = [
        f"flow prove: {status} — {headline} "
        f"(run {run_id}, tree {root})",
        f"  binding: {binding}"
        + (f" (language {language_ref(step)})"
           if language_ref(step) else ""),
        *_input_lines(inputs),
        f"  {change_line}",
        *[f"  {line}" if line else line for line in case_lines],
        f"  {coverage_line}",
        *(extra_lines or []),
        f"  verdicts: {artefact_rel} ({len(data)} bytes, "
        f"sha256 {digest})",
    ]
    if attempt >= 2 and outcome == "FAIL":
        lines.append(
            "  the run's one corrective edit is spent: still "
            "red, the run stops here and reports — a second "
            "failure is terminal for the run, and a new run "
            "is the next move."
        )
    lines.append(
        f"record: {_rel(root, _record_path(root, run_id))} "
        "— the verdicts stand as the run's verdicts "
        "artefact for the steps that need them."
    )
    fields = {
        "state": "done", "run": run_id, "step": "prove",
        "binding": binding, "outcome": outcome,
        "verdicts": artefact_rel, "sha256": digest,
        "bytes": len(data),
        "cases_run": counts["run"],
        "cases_skipped": counts["skipped"],
        "cases": counts["cases"],
    }
    if failed_classes:
        fields["failed_classes"] = failed_classes
    if attempt >= 2:
        fields["attempt"] = attempt
    return status, lines, fields, record
