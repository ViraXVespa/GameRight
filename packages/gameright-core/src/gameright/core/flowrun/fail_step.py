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
from .flow_runs_rel import PACKET_NAME, _record_path, assemble_packet, run_dir
from .language_text import _refusal
from .write_record import _set_entry, _step_entry, _write_record


def _fail_step(
    root: Path,
    record: dict,
    step: dict,
    arm: str,
    moment: datetime,
    problem: str,
) -> tuple[str, list[str], dict, dict]:
    """Record a failed step and render it: an arm that
    cannot complete is a failed step in the record — never
    a fabricated packet, never a silent pass."""
    _set_entry(record, _step_entry(step, arm, "failed", moment, problem))
    write_problem = _write_record(root, record)
    lines = [
        f"flow gather: FAIL — the gather step's {arm} arm "
        f"could not complete (run {record['run']}, tree {root})",
        f"  gather — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "step; no packet was fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"], "arm": arm,
        "error": "arm-incomplete",
    }, record


def _run_assembly(
    root: Path,
    record: dict,
    step: dict,
    task: str,
    moment: datetime,
    registry,
    packet_builder,
) -> tuple[str, list[str], dict, dict]:
    text, targets, missing, problem = assemble_packet(
        root, task, registry, packet_builder
    )
    if problem:
        return _fail_step(root, record, step, "assembly", moment, problem)
    data = text.encode("utf-8")
    packet_path = run_dir(root, record["run"]) / PACKET_NAME
    try:
        packet_path.parent.mkdir(parents=True, exist_ok=True)
        packet_path.write_bytes(data)
    except OSError as exc:
        return _fail_step(
            root, record, step, "assembly", moment,
            f"the packet artefact ({_rel(root, packet_path)}) "
            f"cannot be written: {exc.strerror or exc}",
        )
    digest = hashlib.sha256(data).hexdigest()
    artefacts = {
        "packet": {
            "path": _rel(root, packet_path),
            "sha256": digest,
            "bytes": len(data),
        }
    }
    names = [name for name, _source in targets]
    _set_entry(
        record,
        _step_entry(
            step, "assembly", "done", moment,
            "assembled over "
            f"{len(targets)} target(s): {'; '.join(names)}",
            artefacts, {"targets": names},
        ),
    )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow gather: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "run": record["run"]},
        )
    lines = [
        "flow gather: PASS — the gather step ran its "
        f"assembly arm over {len(targets)} target(s) "
        f"(run {record['run']}, tree {root})",
        "  targets: "
        + "; ".join(f"{name} ({source})" for name, source in targets),
        f"  packet: {_rel(root, packet_path)} ({len(data)} "
        f"bytes, sha256 {digest})",
        "  sources missing: "
        + (", ".join(missing) if missing else "none"),
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the packet stands as the run's packet artefact "
        "for the steps that need it.",
    ]
    return "PASS", lines, {
        "state": "done", "run": record["run"], "arm": "assembly",
        "packet": _rel(root, packet_path), "sha256": digest,
        "bytes": len(data), "targets": len(targets),
    }, record


def _assignment_lines(
    root: Path, record: dict, step: dict, artefact_rel: str
) -> list[str]:
    """The awaiting step rendered: the assignment a driver
    agent acts on — its language's reference, the task, the
    contracted artefact path, and the completing form. The
    language text itself stands in the record (and, for a
    bundled language, under doc skills)."""
    return [
        "flow gather: the gather step's agent arm is "
        f"assigned — run {record['run']} stands awaiting "
        f"its packet (tree {root})",
        f"  gather — agent step, language "
        f"{language_ref(step)}: run the one gather its "
        "language describes over the task, and deposit the "
        "packet at the contracted path.",
        f"  task: {_clip(record['task'], 240)}",
        f"  packet artefact: {artefact_rel} — the step "
        "completes when a non-empty packet stands there.",
        "  complete it with: gameright flow gather --run "
        f"{record['run']} --packet <the packet file>",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the assignment and the language text stand in "
        "the record.",
    ]
