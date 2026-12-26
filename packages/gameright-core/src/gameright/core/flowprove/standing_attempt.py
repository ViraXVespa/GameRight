from __future__ import annotations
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
from .verdicts_name import _refusal, _step_entry_in


def _standing_attempt(record, task, run_id, plan_entry, attempt):
    if record is not None:
        if record.get("task") != task:
            return ("return", _refusal(
                [
                    f"flow prove refused — run {run_id} "
                    "stands for a different task than the "
                    "one named: a run is one task's run. "
                    "Name the run's task, or start a new "
                    "run for this one."
                ],
                {"state": "unverified", "error": "task-mismatch",
                 "step": "prove", "run": run_id},
            ))
        existing = _step_entry_in(record, "prove")
        if existing is not None:
            implement = _step_entry_in(record, "implement")
            reentered = (
                implement is not None and _attempt_of(implement) >= 2
            )
            if (
                _attempt_of(existing) == 1
                and existing["state"] == "done"
                and reentered
                and implement["state"] == "done"
                and not plan_entry["skipped"]
            ):
                # The corrective edit's rerun (issue #611):
                # attempt 1 stands closed, the re-entered
                # implement stands sealed — prove runs its
                # second attempt over the new diff.
                attempt = 2
            elif reentered and implement["state"] == "awaiting":
                return ("return", _refusal(
                    [
                        f"flow prove refused — run {run_id} "
                        "stands inside its corrective edit: "
                        "the re-entered implement (attempt "
                        "2) is still awaiting its diff, so "
                        "the rerun has no change to judge. "
                        "Complete the re-entered implement "
                        "first (gameright flow implement "
                        f"--run {run_id} --diff <file>), "
                        "then prove."
                    ],
                    {"state": "unverified",
                     "error": "input-not-standing",
                     "step": "prove", "run": run_id},
                ))
            elif reentered and implement["state"] == "failed":
                return ("return", _refusal(
                    [
                        f"flow prove refused — run {run_id} "
                        "already records its prove as "
                        f"{existing['state']}, and the "
                        "re-entered implement (attempt 2) "
                        "stands failed: the run's one "
                        "corrective edit produced no edit "
                        "to judge, and the loop is over. "
                        "Start a new run to prove again."
                    ],
                    {"state": "unverified", "error": "already-recorded",
                     "step": "prove", "run": run_id},
                ))
            else:
                return ("return", _refusal(
                    [
                        f"flow prove refused — run {run_id} "
                        "already records its prove as "
                        f"{existing['state']}: the prove step "
                        "runs in one invocation and its entry "
                        "is terminal under the run, as its "
                        "neighbours' are. Start a new run to "
                        "prove again."
                    ],
                    {"state": "unverified", "error": "already-recorded",
                     "step": "prove", "run": run_id},
                ))
    return ("ok", attempt)
