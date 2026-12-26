from __future__ import annotations
from .entries import DECLARATIONS_REL, Deviation, _ENTRY_START_RE, _JOB_LINE_RE


def _split_segments(
    text: str,
) -> tuple[list[str], list[tuple[str | None, list[str]]]] | None:
    """(head, segments) for a workflow text, or None when
    the text carries no readable jobs section — the
    render-side split.

    A segment is one entry at the jobs indent (a job's
    block, or a standing text block) *with* the blank
    separator lines that follow it, exactly as they
    stand: where the judgement's split strips the
    separators as unjudged, the render must put them
    back byte for byte, so the composition below is
    built from segments, not from the judged entries.
    """
    lines = text.split("\n")
    try:
        jobs_at = lines.index("jobs:")
    except ValueError:
        return None
    head = lines[: jobs_at + 1]
    segments: list[tuple[str | None, list[str]]] = []
    current: tuple[str | None, list[str]] | None = None
    for line in lines[jobs_at + 1 :]:
        if _ENTRY_START_RE.match(line):
            match = _JOB_LINE_RE.match(line)
            current = (match.group(1) if match else None, [line])
            segments.append(current)
            continue
        if current is None:
            current = (None, [])
            segments.append(current)
        current[1].append(line)
    return head, segments


def deviated_render(
    rel: str,
    fresh: str,
    existing: str | None,
    deviations: list[Deviation],
) -> tuple[str | None, list[str]]:
    """(text, stale lines) for one workflow's render as deviated.

    The fresh generation with the file's declared
    deviations applied: declared-removed jobs are absent,
    and declared-added jobs' blocks are carried over from
    the installed file (``existing``), standing after the
    generated entries in the order the file carries them.
    The head is the fresh generation's, so the render a
    deviated tree is held to moves with the generator
    exactly as the undeviated one does.

    A declaration whose premise has died yields no text
    and the stale findings in the drift read's own named
    forms, so a regeneration refuses on it before writing
    anything: a removed job the fresh render no longer
    emits, an added job the render now emits, or an added
    job the installed file does not carry (there is no
    block for the render to preserve, and inventing one
    would put words in the consumer's file). A removed
    job standing in the installed file is *not* stale
    here: writing the deviated render is the act that
    removes it, which is the regeneration's office.
    """
    fresh_split = _split_segments(fresh)
    existing_split = (
        _split_segments(existing) if existing is not None else None
    )
    if fresh_split is None or (
        existing is not None and existing_split is None
    ):
        which = (
            "a fresh generation"
            if fresh_split is None
            else "the installed file"
        )
        return None, [
            f"{rel} carries declared deviations in "
            f"{DECLARATIONS_REL}, but {which} has no "
            "readable jobs section, so the deviations "
            "cannot be applied to it.",
            "Restore the workflow's generated shape, "
            "or remove the declarations it cannot be "
            "read against. Nothing was written.",
        ]
    fresh_head, fresh_segments = fresh_split
    existing_segments = existing_split[1] if existing_split else []
    render_jobs = {
        key: lines for key, lines in fresh_segments if key is not None
    }
    standing_jobs = {
        key: lines for key, lines in existing_segments if key is not None
    }

    stale: list[str] = []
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
                    "so there is no block for the render "
                    "to preserve. Add the job to the file, "
                    "or remove the declaration."
                )
    if stale:
        return None, stale

    removed = {d.job for d in deviations if d.action == "removed"}
    added = {d.job for d in deviations if d.action == "added"}
    kept = [
        (key, segment)
        for key, segment in fresh_segments
        if key not in removed
    ]
    carried = [
        (key, segment)
        for key, segment in existing_segments
        if key in added
    ]
    lines = list(fresh_head)
    for key, segment in kept:
        lines += segment
    for key, segment in carried:
        # A carried block standing after the fresh render's
        # last entry needs the blank separator the file's
        # own shape puts between entries, where the fresh
        # tail does not already end in one.
        if lines and lines[-1].strip():
            lines.append("")
        lines += segment
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n", []


def unchecked_deviations(
    deviations: list[Deviation], checked_files: set[str]
) -> list[str]:
    """The stale findings for declarations naming a file
    the check did not judge: the file does not stand as a
    generated workflow under this tree, so the deviation
    recorded on it cannot stand either."""
    lines: list[str] = []
    for deviation in deviations:
        if deviation.file in checked_files:
            continue
        lines.append(
            f"declared deviation cannot stand: "
            f"{deviation.describe()} — that file does not "
            "stand as a generated workflow under this "
            "tree, so there is no deviation on it to "
            f"record. Remove the declaration from "
            f"{DECLARATIONS_REL}."
        )
    return lines
