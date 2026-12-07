"""``wdb look summary``: a job's last run, in brief.

This module carries the two pieces of the demo's session.py that the
rebuild keeps: ``summary`` above (the sanctioned brief read of a job's
run log — the demo's BOT.md mandates ``session.py summary`` as the
only sanctioned way to read run logs) and ``prune`` below, the demo's
``clean`` reborn as automatic log pruning (Vira's decision,
2026-12-07: prune ``_logs/`` by total size; no weekly ``--new-week``
ritual). The rest of session.py is NOT ported: dump/share are
superseded Grok-session archaeology, and py and scratch-server are
dropped. The demo summary's slice/query modes (``--match``,
``--section``, ``--jsonl``, ``--files``) are not ported either — the
brief read is the command; the full log stays on disk and is only
ever read in slices, never dumped.

Run logs keep the demo's layout (its run_log_lib contract), read from
``<root>/_logs/``:

    _logs/<job>/index.txt               newest first: stamp, status,
                                        summary file, note (tab-split)
    _logs/<job>/<stamp>-<job>.txt       one run's summary; its last
                                        RESULT line is the verdict
    _logs/<job>/summary.txt             legacy single-file fallback

The summary is an extraction, not a copy: job, when, the run index,
the verdict (the log's final RESULT line), the RESULT tally, the
failure lines, and the tail — fitted under a hard byte cap (the
audit's redesign target for job summaries is ≤8 KB on stdout; prove
summaries in the demo reached 240 KB). The builder is pure (tree in,
lines out) like the other look builders; the handler is a thin
registry adapter. Missing jobs, missing logs, and a missing root all
degrade to plain-words INFO with exit 0.
"""
from __future__ import annotations

import os
import re
import time
from datetime import datetime
from pathlib import Path

from .look import Found, _clip, _missing_root, _rel, _root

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
    return Found(lines=lines, fields={"job": job, "found": 0})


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
        kept: list[str] = []
        for line in body:
            if line in section:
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
            fields={"job": job, "found": 0},
        )
    if not job:
        jobs = known_jobs(root)
        return Found(
            lines=[
                "Name a job to summarize: `wdb look summary <job>`.",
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
# prune — the demo's `clean`, reborn as automatic log pruning
# --------------------------------------------------------------------------
#
# Vira's decision (2026-12-07): clean is ported as automatic pruning by
# TOTAL SIZE — measure _logs/ as a whole, and when it exceeds the
# budget delete the oldest runs first until it fits. The demo's weekly
# --new-week ritual (wipe every summary at week start) is gone, as are
# its age-based raw-log rules. py and scratch-server are dropped, like
# dump/share before them.
#
# Safety is the design centre, because this command deletes:
# - The default mode is a dry-run report; deletion needs --apply.
# - Nothing outside <root>/_logs/ is ever touched: _logs itself must
#   not be a symlink and must resolve inside the root, symlinked files
#   are never candidates, and every file is re-checked against its job
#   folder before it is unlinked.
# - Each job's newest run is always kept, so `wdb look summary` always
#   has something to read; legacy summary.txt files are kept too.
# - index.txt is never deleted; after a prune it is rewritten keeping
#   only the rows whose summary file still exists (comments and blank
#   lines preserved), which is exactly the contract the summary
#   command's index parsing already tolerates.

# Default total-size budget for a tree's _logs/: generous headroom for
# run summaries (the sanctioned reads are ≤8 KB) while stopping the
# slow creep the audit measured in the demo (264 MB across 351 files).
DEFAULT_MAX_MB = 100
MAX_LISTED_FILES = 12

_RUN_KEY_RE = re.compile(r"^(\d{8}-\d{6}(?:\+\d+)?)-")


def _human(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def _age(path: Path) -> str:
    seconds = max(0, int(time.time() - path.stat().st_mtime))
    if seconds >= 86400:
        return f"{seconds // 86400}d{seconds % 86400 // 3600}h"
    if seconds >= 3600:
        return f"{seconds // 3600}h{seconds % 3600 // 60}m"
    return f"{seconds // 60}m"


def _run_key(name: str) -> str:
    match = _RUN_KEY_RE.match(name)
    return match.group(1) if match else ""


class _Run:
    """One run in a job folder: its stamped files, oldest-key orderable."""

    def __init__(self, job_dir: Path, key: str) -> None:
        self.job_dir = job_dir
        self.key = key
        self.files: list[Path] = []

    @property
    def size(self) -> int:
        return sum(path.stat().st_size for path in self.files)


def _job_runs(job_dir: Path) -> list[_Run]:
    """A job folder's runs, newest first (index order when indexed).

    A run is every stamped file sharing one stamp key — the summary
    plus any same-stamp companions. index.txt and the legacy
    summary.txt are not runs and are never returned here.
    """
    groups: dict[str, _Run] = {}
    for entry in sorted(job_dir.iterdir(), key=lambda p: p.name):
        if not entry.is_file() or entry.is_symlink():
            continue
        if entry.name in (INDEX_NAME, LEGACY_NAME):
            continue
        key = _run_key(entry.name)
        if not key:
            continue
        groups.setdefault(key, _Run(job_dir, key)).files.append(entry)
    if not groups:
        return []
    rows = _index_rows(job_dir)
    indexed: list[str] = []
    for _stamp, _status, filename, _note in rows:
        key = _run_key(filename)
        if key and key in groups and key not in indexed:
            indexed.append(key)
    rest = sorted((k for k in groups if k not in indexed), reverse=True)
    order = indexed + rest
    return [groups[key] for key in order]


def _logs_total(logs: Path) -> int:
    """Total bytes of every real file under _logs/ (links not followed)."""
    total = 0
    for dirpath, dirnames, filenames in os.walk(logs, followlinks=False):
        dirnames[:] = [
            d for d in dirnames if not (Path(dirpath) / d).is_symlink()
        ]
        for name in filenames:
            try:
                total += (Path(dirpath) / name).lstat().st_size
            except OSError:
                continue
    return total


def _rewrite_index(job_dir: Path) -> None:
    """Drop index rows whose summary file is gone; keep the rest as-is."""
    index = job_dir / INDEX_NAME
    if not index.is_file():
        return
    try:
        lines = index.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    kept: list[str] = []
    changed = False
    for line in lines:
        if line.startswith("#") or not line.strip():
            kept.append(line)
            continue
        cells = line.split("\t")
        filename = cells[2] if len(cells) > 2 else ""
        if filename and (job_dir / filename).is_file():
            kept.append(line)
        else:
            changed = True
    if changed:
        index.write_text("\n".join(kept) + "\n", encoding="utf-8")


def build_prune(root: Path, *, max_bytes: int, apply: bool) -> Found:
    """Prune (or, dry-run, plan the pruning of) ``root``'s _logs/."""
    if not root.is_dir():
        return _missing_root(root, "log pruning")
    logs = root / "_logs"
    if not logs.is_dir():
        return Found(
            lines=[
                f"No _logs folder under {root}.",
                "Run logs live in a tree's _logs/<job>/ folders; this tree "
                "has none, so there is nothing to prune.",
                "Pass --root with a tree that carries run logs (a game repo does).",
            ],
            fields={"mode": "applied" if apply else "dry-run", "deleted": 0},
        )
    if logs.is_symlink() or not logs.resolve().is_relative_to(root.resolve()):
        return Found(
            lines=[
                f"Refused: {_rel(root, logs)} is a symbolic link or resolves "
                "outside the root.",
                "Pruning only ever deletes inside a real _logs/ folder under "
                "the given root; a linked one is left exactly as it is.",
            ],
            fields={"mode": "applied" if apply else "dry-run", "deleted": 0},
        )

    job_dirs = sorted(
        (entry for entry in logs.iterdir() if entry.is_dir() and not entry.is_symlink()),
        key=lambda p: p.name,
    )
    total = _logs_total(logs)
    header = [
        "# prune: run logs",
        f"root: {root}",
        f"budget: {_human(max_bytes)} ({max_bytes} bytes); "
        f"current _logs total: {_human(total)} ({total} bytes) "
        f"across {len(job_dirs)} job folder(s)",
        "mode: applied — files below were deleted"
        if apply
        else "mode: dry-run — nothing is deleted (pass --apply to delete)",
    ]
    fields: dict = {
        "mode": "applied" if apply else "dry-run",
        "budget_bytes": max_bytes,
        "before_bytes": total,
        "jobs": len(job_dirs),
    }
    if total <= max_bytes:
        return Found(
            lines=header
            + ["Nothing to prune: _logs/ is already under the budget."],
            fields={**fields, "after_bytes": total, "deleted": 0, "runs": 0, "freed_bytes": 0},
        )

    # Candidates: every run except each job's newest, oldest first.
    candidates: list[_Run] = []
    kept_runs = 0
    for job_dir in job_dirs:
        runs = _job_runs(job_dir)
        if runs:
            kept_runs += 1
            candidates.extend(runs[1:])
    candidates.sort(key=lambda run: (run.key[:15], run.key, run.job_dir.name))

    planned: list[_Run] = []
    remaining = total
    for run in candidates:
        if remaining <= max_bytes:
            break
        planned.append(run)
        remaining -= run.size
    planned_files = [path for run in planned for path in run.files]
    freed = total - remaining

    if not planned:
        return Found(
            lines=header
            + [
                "Nothing to prune: _logs/ is over the budget, but every byte "
                "of it is in kept newest runs, legacy summaries, or files "
                "that are not run logs — pruning deletes none of those.",
            ],
            fields={**fields, "after_bytes": total, "deleted": 0, "runs": 0, "freed_bytes": 0},
        )

    verb = "deleted" if apply else "would delete"
    lines = header + [f"{verb} (oldest runs first; each job's newest run is always kept):"]
    for path in planned_files[:MAX_LISTED_FILES]:
        lines.append(
            f"  {_rel(root, path)} bytes={path.stat().st_size} age={_age(path)}"
        )
    if len(planned_files) > MAX_LISTED_FILES:
        lines.append(
            f"  ... and {len(planned_files) - MAX_LISTED_FILES} more file(s)"
        )
    lines.append(
        f"files: {len(planned_files)} in {len(planned)} run(s); "
        f"{'freed' if apply else 'would free'}: {_human(freed)} ({freed} bytes); "
        f"_logs after: {_human(remaining)} ({remaining} bytes)"
    )
    lines.append(
        f"kept: the newest run of every job ({kept_runs} job(s) with runs), "
        "every index.txt (rewritten to match what remains), and legacy "
        "summary.txt files."
    )
    if remaining > max_bytes:
        lines.append(
            "Still over the budget after deleting every deletable run: the "
            "remaining bulk is kept newest runs or files that are not run "
            "logs, which pruning never deletes."
        )

    if apply:
        logs_resolved = logs.resolve()
        touched_jobs: list[Path] = []
        for run in planned:
            job_resolved = run.job_dir.resolve()
            if not job_resolved.is_relative_to(logs_resolved):
                continue
            for path in run.files:
                if path.is_symlink() or path.resolve().parent != job_resolved:
                    continue
                path.unlink(missing_ok=True)
            if run.job_dir not in touched_jobs:
                touched_jobs.append(run.job_dir)
        for job_dir in touched_jobs:
            _rewrite_index(job_dir)

    return Found(
        lines=lines,
        status="PASS",
        fields={
            **fields,
            "after_bytes": remaining,
            "deleted": len(planned_files),
            "runs": len(planned),
            "freed_bytes": freed,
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


def prune(ctx) -> tuple[str, dict]:
    raw_mb = getattr(ctx.args, "max_mb", None)
    max_mb = DEFAULT_MAX_MB if raw_mb is None else int(raw_mb)
    found = build_prune(
        _root(ctx),
        max_bytes=max(0, max_mb) * 1024 * 1024,
        apply=bool(getattr(ctx.args, "apply", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
