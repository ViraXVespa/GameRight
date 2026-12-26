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
from ..found import _clip, _rel, _routes_data
from ..statuspacket import _iso
from .verdict_name import _seat_lines


def _assignment_lines(
    root: Path, record: dict, entry: dict, artefact_rel: str
) -> list[str]:
    """The awaiting review rendered: the assignment the
    reviewer acts on — the seat, the task, the diff under
    review, the verdict grammar, the completing form."""
    judged = entry["reviews"]
    diff = judged["diff"]
    lines = [
        f"flow review: the review seat is taken — run "
        f"{record['run']} stands awaiting its review "
        f"(tree {root})",
        *_seat_lines(record, entry),
        f"  task: {_clip(record['task'], 240)}",
        f"  the diff under review: {diff['path']} "
        f"({diff['bytes']} bytes, sha256 {diff['sha256']}) "
        f"— implement attempt {judged['attempt']}'s sealed "
        "diff",
        "  verdict: deposit the review at "
        f"{artefact_rel} — APPROVE on the first line to "
        "approve the diff as it stands, or the review "
        "itself as a patch (a unified diff) to answer it "
        "with the change",
        "  complete it with: gameright flow review "
        f"--run {record['run']} --verdict <the review file>",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the seat and its reason stand in the record.",
    ]
    return lines


def _verdict_lines(
    root: Path, record: dict, entry: dict
) -> list[str]:
    """A completed review rendered: its seat, and the
    verdict in the form the grammar read."""
    verdict = entry["verdict"]
    artefact = verdict["artefact"]
    if verdict["form"] == "approved":
        headline = (
            f"flow review: PASS — run {record['run']}'s "
            "review stands: APPROVE (tree "
            f"{root})"
        )
        verdict_line = (
            "  verdict: APPROVE — the diff stands approved "
            f"as it stands ({artefact['path']}, "
            f"{artefact['bytes']} bytes, sha256 "
            f"{artefact['sha256']})"
        )
    else:
        paths = verdict.get("paths") or []
        headline = (
            f"flow review: PASS — run {record['run']}'s "
            "review stands: a patch (tree "
            f"{root})"
        )
        verdict_line = (
            "  verdict: a patch — the review answers the "
            "diff with a change over "
            + (", ".join(paths) if paths else "no named paths")
            + f" ({artefact['path']}, {artefact['bytes']} "
            f"bytes, sha256 {artefact['sha256']})"
        )
    return [
        headline,
        *_seat_lines(record, entry),
        verdict_line,
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the verdict stands in the record beside the "
        "seat that delivered it.",
    ]


def _fail_review(
    root: Path,
    record: dict,
    entry: dict,
    moment: datetime,
    problem: str,
) -> tuple[str, list[str], dict, dict]:
    """Record a failed review and render it: a review that
    cannot complete stands failed in the record — never a
    fabricated verdict, never a silent pass."""
    entry["state"] = "failed"
    entry["detail"] = problem
    entry["at"] = _iso(moment)
    record["reviews"] = [entry]
    write_problem = _write_record(root, record)
    lines = [
        f"flow review: FAIL — the review could not "
        f"complete (run {record['run']}, tree {root})",
        f"  review — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "review; no verdict was fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"],
        "error": "review-incomplete",
    }, record
