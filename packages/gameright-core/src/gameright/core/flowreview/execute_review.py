from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _standing_entry,
    _write_record,
    read_record,
    run_dir,
)
from .verdict_name import _refusal, _review_of
from .seat_review import _seat_review
from .standing_review import _standing_review


def execute_review(
    root: Path,
    *,
    task: str | None,
    run_id: str | None,
    builder_name: str | None,
    moment: datetime | None = None,
    agent_executor=None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): seat the review of
    a run's built diff, and complete it when an executor
    deposits the verdict. ``agent_executor`` is the session
    seam: a callable taking the assignment (a dict naming
    the task, the seat, the diff with its text, and the
    verdict path) and doing the session's half — depositing
    the review at the contracted path. The CLI's executor
    is the --verdict deposit; the tests inject stubs."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    if run_id is None or not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                "flow review refused — a review seats over "
                "a run's recorded diff, so the run must be "
                f"named with --run (the id given, "
                f"{run_id!r}, is not a plain run id: "
                "letters, digits, dashes, dots, underscores, "
                "opening with a letter or digit)"
            ],
            {"state": "unverified", "error": "bad-run-id"},
        )
    record, problem = read_record(root, run_id)
    if problem:
        return _refusal(
            [f"flow review refused — {problem}"],
            {"state": "unverified", "error": "record-unreadable",
             "run": run_id},
        )
    if record is None:
        return _refusal(
            [
                f"flow review refused — no run stands "
                f"under the id {run_id!r} in this tree: "
                "there is no recorded diff to review. Run "
                "the pipeline first (gameright flow gather, "
                "understand, implement), then seat its "
                "review."
            ],
            {"state": "unverified", "error": "no-run",
             "run": run_id},
        )
    if task is not None and record.get("task") != task:
        return _refusal(
            [
                f"flow review refused — run {run_id} stands "
                "for a different task than the one named: a "
                "run is one task's run. Name the run's task, "
                "or review another run."
            ],
            {"state": "unverified", "error": "task-mismatch",
             "run": run_id},
        )
    existing = _review_of(record)
    if existing is not None:
        return _standing_review(
            root, record, existing, builder_name, agent_executor,
            moment,
        )
    return _seat_review(
        root, record, builder_name, agent_executor, moment
    )
