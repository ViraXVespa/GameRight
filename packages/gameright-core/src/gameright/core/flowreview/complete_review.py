from __future__ import annotations
import hashlib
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
from ..found import _clip, _rel, _routes_data
from ..statuspacket import _iso
from .verdict_name import VERDICT_NAME, _refusal, read_verdict
from .assignment_lines import _fail_review, _verdict_lines


def _complete_review(
    root: Path,
    record: dict,
    entry: dict,
    agent_executor,
    moment: datetime,
) -> tuple[str, list[str], dict, dict]:
    """Deposit the reviewer's answer and seal the verdict
    the grammar reads from it: APPROVE on the first line,
    or a patch — anything else is a failed review, its
    detail naming the grammar it was owed."""
    run_id = record["run"]
    artefact_path = run_dir(root, run_id) / VERDICT_NAME
    artefact_rel = _rel(root, artefact_path)
    diff = entry["reviews"]["diff"]
    diff_path = root / str(diff.get("path"))
    diff_text = ""
    if diff_path.is_file():
        diff_text = diff_path.read_text(
            encoding="utf-8", errors="replace"
        )
    assignment = {
        "task": record.get("task"),
        "run": run_id,
        "builder": entry["builder"],
        "seat": entry["seat"],
        "diff": {**diff, "text": diff_text},
        "artefact": artefact_rel,
        "artefact_path": artefact_path,
        "root": root,
    }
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
                "the reviewer session produced no review "
                f"at {artefact_rel} — the review's contract "
                "is a verdict standing at that path; a "
                "review that deposits nothing has not "
                "reviewed"
            )
        else:
            data = artefact_path.read_bytes()
            if not data.strip():
                failure = (
                    f"the review at {artefact_rel} is "
                    "empty — an empty review satisfies the "
                    "review's contract for nothing"
                )
    if failure:
        return _fail_review(root, record, entry, moment, failure)
    text = data.decode("utf-8", errors="replace")
    form, paths, problem = read_verdict(text)
    if problem:
        return _fail_review(root, record, entry, moment, problem)
    digest = hashlib.sha256(data).hexdigest()
    entry["state"] = "done"
    entry["at"] = _iso(moment)
    entry["verdict"] = {
        "form": form,
        "artefact": {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        },
    }
    if form == "patch":
        entry["verdict"]["paths"] = paths
    entry["detail"] = (
        "the reviewer's deposit stands at the contracted "
        "path and speaks the verdict grammar: "
        + (
            "APPROVE on the first line"
            if form == "approved"
            else "a patch"
        )
    )
    record["reviews"] = [entry]
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow review: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "run": run_id},
        )
    return "PASS", _verdict_lines(root, record, entry), {
        "state": "done", "run": run_id,
        "builder": entry["builder"]["profile"],
        "reviewer": entry["seat"]["reviewer"],
        "disposition": entry["seat"]["disposition"],
        "verdict": form, "sha256": digest, "bytes": len(data),
    }, record


class _DepositProblem(Exception):
    """The deposit could not be made; its words are the
    failed review's detail."""


def _deposit_executor(shown_path: str):
    """The CLI's agent executor: deposit the review file
    the reviewer session produced at the contracted path."""
    source = Path(shown_path).expanduser()

    def deposit(assignment: dict) -> None:
        try:
            data = source.read_bytes()
        except OSError as exc:
            raise _DepositProblem(
                f"the deposited review at {shown_path} "
                f"could not be read ({exc.strerror or exc}) "
                "— the review completes on a review file "
                "that stands"
            ) from exc
        target: Path = assignment["artefact_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    return deposit
