from __future__ import annotations
import re
from datetime import datetime
from pathlib import Path
from ..found import Found, _clip, _missing_root, _rel, _root


# Hard budget for the summary body itself, per the audit's redesign 3
# (cap every job summary at ≤8 KB). The contract kit's stdout budget
# applies on top; this cap keeps even the detail file brief.
MAX_SUMMARY_BYTES = 8000


INDEX_ROWS_SHOWN = 6


MAX_FAILURE_LINES = 8


TAIL_LINES = 4


_STAMP_RE = re.compile(r"^(\d{8}-\d{6})(?:\+\d+)?-")


_FAILING = re.compile(r"\b(?:FAIL|ERROR)\b")


INDEX_NAME = "index.txt"


LEGACY_NAME = "summary.txt"


def parse_index(text: str) -> list[tuple[str, str, str, str]]:
    """Index rows (stamp, status, file, note), newest first.

    Comment (#) and blank lines are skipped; short rows are padded,
    exactly the demo's run_log_lib.entries parsing.
    """
    rows: list[tuple[str, str, str, str]] = []
    for line in text.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        cells = (line.split("\t") + ["", "", "", ""])[:4]
        rows.append((cells[0], cells[1], cells[2], cells[3]))
    return rows


def _stamp_when(stamp: str) -> str:
    """'20261207-062007' -> '2026-12-07 06:20:07' ('' if unparsable)."""
    try:
        return datetime.strptime(stamp[:15], "%Y%m%d-%H%M%S").strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return ""


def _stamp_of(name: str) -> str:
    match = _STAMP_RE.match(name)
    return match.group(1) if match else ""


def _index_rows(job_dir: Path) -> list[tuple[str, str, str, str]]:
    """Valid index rows: rows whose summary file is still on disk."""
    index = job_dir / INDEX_NAME
    if not index.is_file():
        return []
    try:
        text = index.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [row for row in parse_index(text) if row[2] and (job_dir / row[2]).is_file()]


def _stamped_summaries(job_dir: Path) -> list[Path]:
    """Stamped summary files in a job folder, newest stamp first."""
    if not job_dir.is_dir():
        return []
    found = [
        path
        for path in job_dir.iterdir()
        if path.is_file() and path.suffix == ".txt" and _stamp_of(path.name)
    ]
    return sorted(found, key=lambda path: path.name, reverse=True)


def _latest_file(job_dir: Path) -> Path | None:
    rows = _index_rows(job_dir)
    if rows:
        return job_dir / rows[0][2]
    stamped = _stamped_summaries(job_dir)
    if stamped:
        return stamped[0]
    legacy = job_dir / LEGACY_NAME
    return legacy if legacy.is_file() else None


def known_jobs(root: Path) -> list[str]:
    """Job names under _logs/ that have any readable summary, sorted."""
    logs = root / "_logs"
    if not logs.is_dir():
        return []
    return sorted(
        entry.name
        for entry in logs.iterdir()
        if entry.is_dir() and _latest_file(entry) is not None
    )


def _no_runs(root: Path, job: str) -> Found:
    jobs = known_jobs(root)
    lines = [
        f'No runs recorded for job "{job}" under {root / "_logs"}.',
        "Jobs with a summary: " + (", ".join(jobs) if jobs else "(none yet)"),
        "A job appears here after a tool has written a run log for it "
        "(_logs/<job>/, one stamped summary per run).",
    ]
    return Found(lines=lines, status="FAIL", fields={"job": job, "found": 0, "error": "unknown-job"})
