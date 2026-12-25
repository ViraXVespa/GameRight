"""``gameright look summary``: a job's last run, in brief.

This module carries ``summary`` (the sanctioned brief read of a job's
run log — the demo's BOT.md mandates ``session.py summary`` as the
only sanctioned way to read run logs) plus the run-log layout parsing
(index rows, stamps, the legacy fallback) that this read shares with
its write-side counterpart, ``gameright doc prune`` (``gameright.doc.prune`` —
the demo's ``clean`` reborn as automatic log pruning, housed in the
doc group because it deletes). The rest of session.py is NOT ported:
dump/share are
superseded Grok-session archaeology, and py and scratch-server are
dropped. The demo summary's slice/query modes (``--match``,
``--section``, ``--jsonl``, ``--files``) are not ported either — the
brief read is the command; the full log stays on disk and is only
ever read in slices, never dumped.

session.py's sibling slice.py — the demo's Build session
machinery (open / start / plan / adjust / expand / gather-pick /
commit over session-plan.md) — stood unported under the
disposition recorded here with the session machinery's own
(issue #550): the gathered-index core superseded by the GUIP
flow's Gather step (``gameright flow gather``, issue #552),
plan's seed, adjust's maintained index and expand's rendered
packet replaced by per-run assembly (an artefact of the tree,
not of a session: the maintained-index model superseded
deliberately, not dropped silently), the agent arm
gather-pick's model-refined gather grown into a step, and the
plan's kept sections living on as the flow's records. That
disposition was tested against the artefacts it claimed to
describe (issue #1347) and did not survive its own specimens:
the functions were distributed, the form that forced them was
not. The Author's later word (issue #1334) commissioned the
carry, and the slice machinery now stands in this package as
the worker protocol — ``gameright slice open / start / plan /
adjust / expand`` over session-plan.md, in
``gameright.core.sliceindex`` / ``sliceplan`` / ``sliceadjust``
/ ``sliceexpand`` / ``sliceopen``, generalized on the carried
map: the seed keyed on design/routes.yaml + design/code-map.md
rather than the demo's own tree, the flow's records bound in
as the kept heads' content source, and the Approach carrying
its weighing behind the card's refusal. The lifecycle that
stays project-layer is the demo's programme around the core —
the week-branch model and its push ritual (commit),
references (Build-task visual-reference grants), and the
User-run launcher's folder trust — staying with the game
repos as the week system does (``gameright.godot.ship``).

This module lives in gameright-core (reorganization step 4.0): the
run-log surface is shared by ``gameright look summary`` (the read
side) and ``gameright doc prune`` (the write side, ``gameright.doc.prune``),
and core is the one home both sides may import without a sideways
toolset-to-toolset dependency.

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

import re
from datetime import datetime
from pathlib import Path

from .found import Found, _clip, _missing_root, _rel, _root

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
