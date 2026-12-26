from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from ..flowcheck import (
    _declaration_path,
    _experiment,
    _language_homes,
    _refuse_experiment,
    language_ref,
    read_flow,
)
from ..found import _clip, _rel, _subset_scan_problem, parse_routes
from .flow_runs_rel import PACKET_NAME, _record_path, read_record, run_dir
from .fail_step import _assignment_lines, _fail_step
from .language_text import _language_text, _refusal
from .write_record import _set_entry, _step_entry, _write_record


def _run_agent(
    root: Path,
    record: dict,
    step: dict,
    task: str,
    moment: datetime,
    existing: dict | None,
    agent_executor,
    steps: list | None = None,
) -> tuple[str, list[str], dict, dict]:
    run_id = record["run"]
    packet_path = run_dir(root, run_id) / PACKET_NAME
    artefact_rel = _rel(root, packet_path)
    if existing is not None and agent_executor is None:
        return "INFO", _assignment_lines(root, record, step, artefact_rel), {
            "state": "awaiting", "run": run_id, "arm": "agent",
            "language": language_ref(step),
        }, record
    language_text, problem = _language_text(root, step, steps)
    if problem:
        return _fail_step(root, record, step, "agent", moment, problem)
    assignment = {
        "task": task,
        "language": language_ref(step),
        "language_text": language_text,
        "artefact": artefact_rel,
        "artefact_path": packet_path,
        "run": run_id,
        "root": root,
    }
    if agent_executor is None:
        _set_entry(
            record,
            _step_entry(
                step, "agent", "awaiting", moment,
                "the assignment stands: the task and the "
                "step's language are recorded here, and the "
                f"packet artefact is owed at {artefact_rel}",
                {},
                {"assignment": {
                    "language": language_ref(step),
                    "language_text": language_text,
                    "artefact": artefact_rel,
                }},
            ),
        )
        write_problem = _write_record(root, record)
        if write_problem:
            return _refusal(
                [f"flow gather: FAIL — {write_problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "run": run_id},
            )
        return "INFO", _assignment_lines(root, record, step, artefact_rel), {
            "state": "awaiting", "run": run_id, "arm": "agent",
            "language": language_ref(step),
        }, record
    failure = ""
    try:
        packet_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        failure = (
            f"the run's home ({_rel(root, packet_path.parent)}) "
            f"cannot be created: {exc.strerror or exc}"
        )
    if not failure:
        try:
            agent_executor(assignment)
        except Exception as exc:  # the session is another agent's work
            failure = _clip(str(exc), 200) or type(exc).__name__
    data = b""
    if not failure:
        if not packet_path.is_file():
            failure = (
                "the agent session produced no packet "
                f"artefact at {artefact_rel} — the step's "
                "contract is a packet standing at that "
                "path; a gather that deposits nothing has "
                "not gathered"
            )
        else:
            data = packet_path.read_bytes()
            if not data.strip():
                failure = (
                    f"the packet artefact at {artefact_rel} "
                    "is empty — an empty packet satisfies "
                    "the step's contract for nothing"
                )
    if failure:
        return _fail_step(root, record, step, "agent", moment, failure)
    digest = hashlib.sha256(data).hexdigest()
    artefacts = {
        "packet": {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        }
    }
    _set_entry(
        record,
        _step_entry(
            step, "agent", "done", moment,
            "the agent session's packet stands at the "
            "contracted path and satisfies the step's "
            "contract (present, non-empty)",
            artefacts,
        ),
    )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow gather: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "run": run_id},
        )
    lines = [
        "flow gather: PASS — the gather step ran its agent "
        f"arm (run {run_id}, tree {root})",
        f"  language: {language_ref(step)}",
        f"  packet: {artefact_rel} ({len(data)} bytes, "
        f"sha256 {digest})",
        f"record: {_rel(root, _record_path(root, run_id))} "
        "— the packet stands as the run's packet artefact "
        "for the steps that need it.",
    ]
    return "PASS", lines, {
        "state": "done", "run": run_id, "arm": "agent",
        "language": language_ref(step), "packet": artefact_rel,
        "sha256": digest, "bytes": len(data),
    }, record


class _DepositProblem(Exception):
    """The --packet deposit could not be made; its words are
    the failed step's detail."""


def _deposit_executor(shown_path: str):
    """The CLI's agent executor: deposit the packet file
    the agent session produced at the contracted path."""
    source = Path(shown_path).expanduser()

    def deposit(assignment: dict) -> None:
        try:
            data = source.read_bytes()
        except OSError as exc:
            raise _DepositProblem(
                f"the deposited packet at {shown_path} "
                f"could not be read ({exc.strerror or exc}) "
                "— the agent arm completes on a packet file "
                "that stands"
            ) from exc
        target: Path = assignment["artefact_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    return deposit


def _task(ctx, root: Path, run_arg: str) -> tuple[str, str]:
    """(task, problem): the run's task, from --task or
    --task-file — or, for a named run's continuation, from
    the run's own record (the completing invocation names
    the run, and the record carries its task)."""
    text = str(getattr(ctx.args, "task", "") or "").strip()
    file_arg = str(getattr(ctx.args, "task_file", "") or "")
    if text and file_arg:
        return "", (
            "the task is named twice — name it once, with "
            "--task or --task-file"
        )
    if file_arg:
        try:
            text = Path(file_arg).expanduser().read_text(
                encoding="utf-8-sig"
            ).strip()
        except (OSError, UnicodeDecodeError):
            return "", (
                f"the task file at {file_arg} could not be "
                "read as UTF-8 text — the task is the run's "
                "seed; name a readable file, or the task "
                "itself with --task"
            )
    if not text and run_arg:
        record, _problem = read_record(root, run_arg)
        if record is not None:
            text = str(record.get("task") or "").strip()
    if not text:
        return "", (
            "no task was named — the gather runs on a task "
            "(the run's seed): name it with --task or "
            "--task-file; a gather with no task gathers "
            "nothing"
        )
    return text, ""
