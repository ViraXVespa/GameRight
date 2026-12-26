from __future__ import annotations
from datetime import datetime
from pathlib import Path
from ..found import Found, _clip, _missing_root, _rel, _root
from .index import INDEX_ROWS_SHOWN, LEGACY_NAME, MAX_FAILURE_LINES, MAX_SUMMARY_BYTES, TAIL_LINES, _FAILING, _index_rows, _no_runs, _stamp_of, _stamp_when, _stamped_summaries, known_jobs


def _fit(lines: list[str], sections: dict[str, list[str]]) -> list[str]:
    """Trim droppable sections until the body fits MAX_SUMMARY_BYTES.

    Sections are dropped in the order given by ``sections`` (name ->
    lines, earliest = dropped first); a dropped section leaves a note
    line in its place. Header and verdict lines are never dropped.
    """
    body = list(lines)
    total = sum(len(line.encode("utf-8")) + 1 for line in body)
    for name, section in sections.items():
        if total <= MAX_SUMMARY_BYTES or not section:
            break
        note = f"  ... {len(section)} {name} line(s) left in the full log (summary budget)"
        # Membership is the only question asked of the section, so it is
        # held as a set: a list scan per body line made the trimmer
        # quadratic in the body size.
        section_lines = set(section)
        kept: list[str] = []
        for line in body:
            if line in section_lines:
                if note not in kept:
                    kept.append(note)
                total -= len(line.encode("utf-8")) + 1
            else:
                kept.append(line)
        total += len(note.encode("utf-8")) + 1
        body = kept
    return body


def build_summary(
    root: Path,
    job: str,
    *,
    run: int = 1,
    index_only: bool = False,
) -> Found:
    """The brief read of one run of ``job`` from ``root``'s _logs/."""
    if not root.is_dir():
        return _missing_root(root, f'a summary for job "{job}"')
    if not (root / "_logs").is_dir():
        return Found(
            lines=[
                f"No _logs folder under {root}.",
                "Run summaries live in a tree's _logs/<job>/ folder; "
                "this tree has none, so no job has recorded a run here.",
                "Pass --root with a tree that carries run logs (a game repo does).",
            ],
            status="FAIL",
            fields={"job": job, "found": 0, "error": "unknown-job"},
        )
    if not job:
        jobs = known_jobs(root)
        return Found(
            lines=[
                "Name a job to summarize: `gameright look summary <job>`.",
                "Jobs with a summary: " + (", ".join(jobs) if jobs else "(none yet)"),
            ],
            fields={"found": 0, "jobs": len(jobs)},
        )

    job_dir = root / "_logs" / job
    rows = _index_rows(job_dir)
    run_count = len(rows)
    target: Path | None = None
    when = ""
    if rows:
        if not 1 <= run <= len(rows):
            return Found(
                lines=[
                    f'Job "{job}" has {len(rows)} recorded run(s); '
                    f"--run {run} is outside 1-{len(rows)}.",
                    "Run 1 is the newest; higher numbers go back in time.",
                ],
                fields={"job": job, "found": 0, "runs": len(rows)},
            )
        stamp, _status, filename, _note = rows[run - 1]
        target = job_dir / filename
        when = _stamp_when(stamp)
    else:
        stamped = _stamped_summaries(job_dir)
        run_count = len(stamped)
        if stamped:
            if not 1 <= run <= len(stamped):
                return Found(
                    lines=[
                        f'Job "{job}" has {len(stamped)} stamped run(s) and no index; '
                        f"--run {run} is outside 1-{len(stamped)}.",
                        "Run 1 is the newest; higher numbers go back in time.",
                    ],
                    fields={"job": job, "found": 0, "runs": len(stamped)},
                )
            target = stamped[run - 1]
            when = _stamp_when(_stamp_of(target.name))
        elif (job_dir / LEGACY_NAME).is_file():
            if run != 1:
                return Found(
                    lines=[
                        f'Job "{job}" has a single legacy summary.txt; '
                        f"--run {run} does not apply.",
                    ],
                    fields={"job": job, "found": 0, "runs": 1},
                )
            target = job_dir / LEGACY_NAME
            run_count = 1
    if target is None or not target.is_file():
        return _no_runs(root, job)

    try:
        raw = target.read_bytes()
    except OSError:
        return _no_runs(root, job)
    text = raw.decode("utf-8", errors="replace")
    body_lines = text.splitlines()
    if not when:
        when = datetime.fromtimestamp(target.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    rel = _rel(root, target)

    header = [
        f"# summary: {job}",
        f"root: {root}",
        f"log: {rel} bytes={len(raw)} lines={len(body_lines)} when={when}",
    ]
    index_block: list[str] = []
    if rows:
        header.append(f"runs: {len(rows)} recorded; showing run {run} (1 = newest)")
        index_block.append("index (newest first):")
        for i, (stamp, status, _filename, note) in enumerate(rows[:INDEX_ROWS_SHOWN], 1):
            mark = ">" if i == run else " "
            index_block.append(f" {mark} {i} {stamp} {status} {_clip(note, 120)}".rstrip())
        if len(rows) > INDEX_ROWS_SHOWN:
            index_block.append(f"  ... and {len(rows) - INDEX_ROWS_SHOWN} older run(s) in the index")
    elif target.name == LEGACY_NAME:
        header.append("runs: legacy summary.txt (no per-run index)")
    else:
        header.append(f"runs: {len(_stamped_summaries(job_dir))} stamped run(s), no index; showing run {run}")

    if index_only:
        lines = header + (index_block or ["index: none (no index.txt rows for this job)"])
        return Found(
            lines=lines,
            status="PASS",
            fields={"job": job, "runs": len(rows), "found": 1},
        )

    result_lines = [line for line in body_lines if line.startswith("RESULT ")]
    verdict_line = result_lines[-1] if result_lines else ""
    verdict = verdict_line.split()[1] if len(verdict_line.split()) > 1 else ""
    if not verdict and rows:
        verdict = rows[run - 1][1]
    fail_count = sum(1 for line in result_lines if line.startswith("RESULT FAIL"))

    failures = [
        f"  {_clip(line.strip())}"
        for line in body_lines
        if _FAILING.search(line)
        and line != verdict_line
        and not line.strip().startswith("(no ")
    ]
    failure_block: list[str] = []
    if failures:
        failure_block.append(f"failures ({len(failures)} line(s) mention FAIL or ERROR):")
        failure_block.extend(failures[:MAX_FAILURE_LINES])
        if len(failures) > MAX_FAILURE_LINES:
            failure_block.append(
                f"  ... and {len(failures) - MAX_FAILURE_LINES} more in the full log"
            )

    tail = [_clip(line) for line in body_lines[-TAIL_LINES:] if line.strip()]
    if verdict_line and tail and tail[-1] == verdict_line:
        tail = tail[:-1]
    tail_block = ["tail:"] + [f"  {line}" for line in tail] if tail else []

    lines = header + index_block + [
        f"verdict: {verdict_line}" if verdict_line else "verdict: (no RESULT line in this log)",
        f"results: {len(result_lines)} RESULT line(s), {fail_count} FAIL",
    ] + failure_block + tail_block + [
        f"full log: {rel} ({len(raw)} bytes) stays on disk — read it in slices, never whole.",
    ]
    lines = _fit(
        lines,
        {
            "tail": [f"  {line}" for line in tail],
            "failure": failure_block[1:],
            "index": index_block[1:],
        },
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "job": job,
            "run": run,
            "runs": run_count,
            "verdict": verdict or "unknown",
            "bytes": len(raw),
            "lines": len(body_lines),
            "found": 1,
        },
    )


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def summary(ctx) -> tuple[str, dict]:
    found = build_summary(
        _root(ctx),
        str(getattr(ctx.args, "job", "") or ""),
        run=int(getattr(ctx.args, "run", 1) or 1),
        index_only=bool(getattr(ctx.args, "index", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
