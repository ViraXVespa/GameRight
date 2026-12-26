from __future__ import annotations
import json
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
from ..statuspacket import _iso
from .flow_runs_rel import FLOW_RUNS_REL, RECORD_NAME, _record_path, read_record, run_dir


def _write_record(root: Path, record: dict) -> str:
    """'' or a plain-words problem: write the run's record."""
    path = _record_path(root, record["run"])
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(record, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        return (
            f"the run record ({_rel(root, path)}) cannot be "
            f"written: {exc.strerror or exc}"
        )
    return ""


def new_run_id(root: Path, moment: datetime) -> str:
    """A fresh run id from the instant, suffixed while the
    id is taken: runs are told apart by their records, and
    no run overwrites another's."""
    base = moment.strftime("%Y%m%dT%H%M%SZ")
    candidate, number = base, 2
    while run_dir(root, candidate).exists():
        candidate, number = f"{base}-{number}", number + 1
    return candidate


def _step_entry(
    step: dict,
    arm: str | None,
    state: str,
    moment: datetime,
    detail: str,
    artefacts: dict | None = None,
    extra: dict | None = None,
    attempt: int = 1,
) -> dict:
    entry = {
        "step": step["name"],
        "attempt": attempt,
        "owner": step["owner"],
        "kind": step["kind"],
        "arm": arm,
        "language": language_ref(step),
        "state": state,
        "at": _iso(moment),
        "detail": detail,
        "artefacts": artefacts or {},
    }
    if extra:
        entry.update(extra)
    return entry


def _attempt_of(entry: dict) -> int:
    """An entry's attempt number: entries written before
    attempts were stated carry no field and read as
    attempt 1."""
    try:
        return int(entry.get("attempt") or 1)
    except (TypeError, ValueError):
        return 1


def _standing_entry(record: dict, name: str) -> dict | None:
    """A step's standing entry: its highest-attempt entry
    (the latest written, on a tie). Earlier attempts stand
    closed beside it; readers that resolve a step's state
    or artefacts read the standing entry, never a closed
    attempt."""
    standing: dict | None = None
    for item in record["steps"]:
        if item.get("step") != name:
            continue
        if standing is None or _attempt_of(item) >= _attempt_of(standing):
            standing = item
    return standing


def _set_entry(record: dict, entry: dict) -> None:
    """Stand one step attempt's entry in the record: an
    attempt has one standing entry — its latest state
    replaces the earlier (an awaiting attempt sealed by
    its deposit) — and a different attempt of the same
    step is a different entry, appended, never a rewrite
    of the closed one."""
    record["steps"] = [
        item
        for item in record["steps"]
        if not (
            item.get("step") == entry["step"]
            and _attempt_of(item) == _attempt_of(entry)
        )
    ]
    record["steps"].append(entry)


def _attempt_artefact_name(name: str, attempt: int) -> str:
    """An attempt's artefact file name: attempt 1 keeps
    the contracted plain name (every standing record reads
    unchanged); a later attempt's artefact is stated
    by its attempt — ``diff.2.patch``, ``verdicts.2.md`` —
    so no attempt overwrites a closed attempt's artefact."""
    if attempt <= 1:
        return name
    stem, dot, suffix = name.partition(".")
    if not dot:
        return f"{name}.{attempt}"
    return f"{stem}.{attempt}.{suffix}"


def _gather_entry(record: dict) -> dict | None:
    return _standing_entry(record, "gather")


def _diff_change_set(text: str) -> tuple[list[str], set[str]]:
    """(changed paths, status letters) read out of a
    unified diff — the change a diff carries. Paths come
    from the file headers (``--- a/…`` / ``+++ b/…`` and
    the rename lines); a file whose new side is /dev/null
    is a deletion (status D), a rename carries its old
    path under R — the triggers a path pattern cannot
    see, in the letters the case router reads. The prove
    step's selection reads a diff through this, and the
    corrective edit's footprint is read out of two diffs
    through it."""
    changed: list[str] = []
    statuses: set[str] = set()

    def note(path: str) -> None:
        if path and path != "/dev/null" and path not in changed:
            changed.append(path)

    pending_old: str | None = None
    for raw in text.splitlines():
        if raw.startswith("--- "):
            pending_old = raw[4:].strip()
        elif raw.startswith("+++ "):
            new = raw[4:].strip()
            if new == "/dev/null":
                if pending_old and pending_old != "/dev/null":
                    old = pending_old[2:] if pending_old.startswith(
                        ("a/", "b/")
                    ) else pending_old
                    note(old)
                    statuses.add("D")
            else:
                note(new[2:] if new.startswith(("a/", "b/")) else new)
            pending_old = None
        elif raw.startswith("rename from "):
            note(raw[len("rename from "):].strip())
            statuses.add("R")
        elif raw.startswith("rename to "):
            note(raw[len("rename to "):].strip())
    return changed, statuses


def count_corrections(root: Path) -> tuple[dict, list[str]]:
    """(counts, unreadable run ids): the flow-prove
    discipline's counting, read from the run records
    alone — how many runs stand under the tree's
    ``flow-runs/``, how many used their one corrective
    edit (a corrections entry stands in the record), how
    the re-entered runs' reruns ended (the standing prove
    entry is attempt 2: its outcome), and how many
    corrections stand unsealed (the re-entered implement
    never sealed an edit). No counter is kept beside the
    records; a record that cannot be read is named in
    the second return, never silently skipped."""
    counts = {
        "runs": 0,
        "corrections": 0,
        "unsealed": 0,
        "rerun_passed": 0,
        "rerun_failed": 0,
        "rerun_not_run": 0,
    }
    unreadable: list[str] = []
    runs_root = Path(root) / FLOW_RUNS_REL
    if not runs_root.is_dir():
        return counts, unreadable
    for record_path in sorted(runs_root.glob(f"*/{RECORD_NAME}")):
        run_id = record_path.parent.name
        record, problem = read_record(root, run_id)
        if record is None:
            if problem:
                unreadable.append(run_id)
            continue
        counts["runs"] += 1
        corrections = record.get("corrections") or []
        if not corrections:
            continue
        counts["corrections"] += 1
        if corrections[0].get("state") != "sealed":
            counts["unsealed"] += 1
        prove = _standing_entry(record, "prove")
        if (
            prove is not None
            and _attempt_of(prove) >= 2
            and prove.get("state") == "done"
        ):
            if prove.get("outcome") == "PASS":
                counts["rerun_passed"] += 1
            elif prove.get("outcome") == "FAIL":
                counts["rerun_failed"] += 1
            else:
                counts["rerun_not_run"] += 1
        else:
            counts["rerun_not_run"] += 1
    return counts, unreadable
