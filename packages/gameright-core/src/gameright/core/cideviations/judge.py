from __future__ import annotations
from dataclasses import dataclass, field
from .entries import DECLARATIONS_REL, Deviation, _job_entries, _split_workflow


@dataclass
class FileJudgement:
    """One workflow file's judgement against its declared
    deviations: the lines for the read's face, whether the
    file stands as declared, and the declarations that
    stood in effect on it."""

    status: str  # "PASS" or "FAIL"
    error: str | None  # None, or a "*-stale"/"*-unreadable" word
    lines: list[str]
    in_effect: list[Deviation]


def judge_workflow(
    rel: str,
    fresh: str,
    existing: str,
    deviations: list[Deviation],
    version: str,
) -> FileJudgement:
    """Judge one installed workflow against its render as deviated.

    ``deviations`` are the declarations naming this file.
    The judgement is the deviated block comparison plus
    the standing of each declaration: a declaration whose
    deviation no longer stands is a stale finding and
    fails the read even where the blocks agree, because a
    record that no longer matches the tree is itself the
    drift the declaration exists to prevent.
    """
    fresh_split = _split_workflow(fresh)
    existing_split = _split_workflow(existing)
    if fresh_split is None or existing_split is None:
        which = (
            "a fresh generation"
            if fresh_split is None
            else "the installed file"
        )
        return FileJudgement(
            status="FAIL",
            error="deviation-unreadable",
            lines=[
                f"{rel} carries declared deviations in "
                f"{DECLARATIONS_REL}, but {which} has no "
                "readable jobs section, so the deviations "
                "cannot be checked against it.",
                "Restore the workflow's generated shape, "
                "or remove the declarations it cannot be "
                "read against. Nothing was written.",
            ],
            in_effect=[],
        )
    fresh_head, fresh_entries = fresh_split
    existing_head, existing_entries = existing_split
    render_jobs = _job_entries(fresh_entries)
    standing_jobs = _job_entries(existing_entries)

    stale: list[str] = []
    in_effect: list[Deviation] = []
    for deviation in deviations:
        if deviation.action == "removed":
            if deviation.job not in render_jobs:
                stale.append(
                    f"declared deviation no longer stands: "
                    f"{deviation.describe()} — a fresh "
                    "generation carries no such job, so "
                    "there is nothing left to remove. "
                    "Remove the declaration from "
                    f"{DECLARATIONS_REL}, or restore the "
                    "surface that earns the job."
                )
            elif deviation.job in standing_jobs:
                stale.append(
                    f"declared deviation not in effect: "
                    f"{deviation.describe()} — the job "
                    "stands in the installed file, so the "
                    "deviation the declaration records is "
                    "not the file's state. Remove the job "
                    "from the file, or remove the "
                    "declaration."
                )
            else:
                in_effect.append(deviation)
        else:  # added
            if deviation.job in render_jobs:
                stale.append(
                    f"declared deviation no longer stands: "
                    f"{deviation.describe()} — a fresh "
                    "generation now emits that job, so the "
                    "declaration's premise is gone. Remove "
                    f"the declaration from {DECLARATIONS_REL}."
                )
            elif deviation.job not in standing_jobs:
                stale.append(
                    f"declared deviation not in effect: "
                    f"{deviation.describe()} — the "
                    "installed file carries no such job, "
                    "so the deviation the declaration "
                    "records is not the file's state. Add "
                    "the job to the file, or remove the "
                    "declaration."
                )
            else:
                in_effect.append(deviation)

    removed = {d.job for d in in_effect if d.action == "removed"}
    added = {d.job for d in in_effect if d.action == "added"}
    expected = [
        entry for entry in fresh_entries if entry.key not in removed
    ]
    actual = [
        entry for entry in existing_entries if entry.key not in added
    ]
    drift_lines: list[str] = []
    if fresh_head != existing_head or expected != actual:
        places: list[str] = []
        if fresh_head != existing_head:
            places.append("the text before its jobs")
        expected_jobs = {
            entry.key: entry.lines
            for entry in expected
            if entry.key is not None
        }
        actual_jobs = {
            entry.key: entry.lines
            for entry in actual
            if entry.key is not None
        }
        for key in sorted(set(expected_jobs) | set(actual_jobs)):
            if expected_jobs.get(key) != actual_jobs.get(key):
                places.append(f"job {key}")
        expected_text = [
            entry.lines for entry in expected if entry.key is None
        ]
        actual_text = [
            entry.lines for entry in actual if entry.key is None
        ]
        if expected_text != actual_text:
            places.append("the comment text between its jobs")
        drift_lines.append(
            f"{rel} differs from what this tree and "
            f"gameright {version} would generate"
            + (
                ", as deviated by the tree's declared "
                "deviations"
                if in_effect
                else ""
            )
            + ": the tree's check surfaces or the "
            "generating version have moved since it was "
            "written, or it was edited by hand beyond "
            "what the declarations record."
        )
        if places:
            drift_lines.append(
                "The difference stands in: "
                + ", ".join(places)
                + "."
            )
        drift_lines.append(
            "Hand edits are yours to keep — the file is "
            "owned once generated. To regenerate instead, "
            "run `gameright setup ci --force`; to own an "
            f"edit as a deviation, declare it in "
            f"{DECLARATIONS_REL}. Nothing was written."
        )

    lines = stale + drift_lines
    if lines:
        error = "deviation-stale" if stale else "workflow-stale"
        return FileJudgement(
            status="FAIL", error=error, lines=lines, in_effect=in_effect
        )
    lines = [
        f"{rel} is what this tree and gameright {version} "
        "would generate, as deviated by the tree's "
        "declared deviations:"
    ]
    lines += [
        f"  declared: {deviation.describe()}"
        for deviation in in_effect
    ]
    return FileJudgement(
        status="PASS", error=None, lines=lines, in_effect=in_effect
    )
