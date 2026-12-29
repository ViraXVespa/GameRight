"""``gameright media freezescan``: per-clip freeze statistics —
the first-pass motion check on captured clips.

The Video B production's hand-rolled scan wrapped ffmpeg's
freezedetect filter into the numbers a reviewer actually
reads — the freeze runs, the total frozen time, the worst
run — because "does this clip move" is a measurement, not a
scrub. Issue #385 ports it as part of the media verification
group: honestly thin on its own (a filter wrapper), it earns
its place beside seqextract and joincheck as the group's
motion leg. Each clip reports its duration, its freeze runs
(start and length), the frozen total and the worst run; the
fields carry the same numbers for callers. ``--max-worst``
and ``--max-total`` turn the report into a verdict: a clip
over either limit fails, in plain words, with the measured
number in the sentence. The command writes nothing.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from gameright.core.found import Found

from .clip import ClipError, info

_EVENT = re.compile(
    r"lavfi\.freezedetect\.freeze_(start|end|duration):\s*([0-9.]+)")


def scan_clip(path: Path, noise: float, min_dur: float,
              first_info: dict | None = None) -> dict:
    """{duration, runs: [(start, seconds)], freeze_total,
    worst_run} for one clip, from freezedetect's own events.
    A freeze still open at the end of the file runs to the
    file's end. A caller that already probed the clip threads
    its result in as first_info, in clip.join's form (issue
    #346), instead of paying a second ffprobe for the same
    file: the duration — and with it the end an open run runs
    to — stands from the threaded probe."""
    if first_info is not None:
        total = float(first_info["sec"])
    else:
        try:
            total = float(info(path)["sec"])
        except (ClipError, KeyError, TypeError, ValueError):
            raise ClipError(f"ffprobe found no video stream in "
                            f"{path}") from None
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-vf",
         f"freezedetect=n={noise:g}dB:d={min_dur:g}",
         "-f", "null", "-"],
        capture_output=True, text=True)
    if p.returncode != 0:
        last = (p.stderr.strip().splitlines() or ["?"])[-1]
        raise ClipError(f"ffmpeg could not scan {path}: {last}")
    runs: list[tuple[float, float]] = []
    start: float | None = None
    dur: float | None = None
    for kind, raw in _EVENT.findall(p.stderr):
        value = float(raw)
        if kind == "start":
            start, dur = value, None
        elif kind == "duration":
            dur = value
        elif kind == "end" and start is not None:
            runs.append((start, dur if dur is not None
                         else value - start))
            start, dur = None, None
    if start is not None:
        runs.append((start, dur if dur is not None
                     else max(0.0, total - start)))
    return {
        "duration": round(total, 2),
        "runs": [(round(s, 2), round(d, 2)) for s, d in runs],
        "freeze_total": round(sum(d for _s, d in runs), 2),
        "worst_run": round(max((d for _s, d in runs),
                               default=0.0), 2),
    }


def build_freezescan(clips: list[Path], noise: float,
                     min_dur: float, max_worst: float | None,
                     max_total: float | None) -> Found:
    """Scan every clip; all files are proven to exist before
    the first scan runs."""
    fail = {"problems": 1, "found": 0}
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return Found(
            lines=["ffmpeg and ffprobe are not on PATH; the "
                   "freeze scan cannot run without them."],
            status="FAIL", fields=fail)
    if not clips:
        return Found(
            lines=["freezescan names no clips: pass at least one "
                   "clip to scan. Nothing was checked."],
            status="FAIL", fields=fail)
    for path in clips:
        if not path.is_file():
            return Found(
                lines=[f"Clip not found: {path}. "
                       f"Nothing was checked."],
                status="FAIL", fields=fail)
    lines = [f"freezescan (freezedetect at {noise:g} dB, runs "
             f"of {min_dur:g}s or longer)"]
    rows: list[dict] = []
    problems = 0
    for path in clips:
        try:
            stats = scan_clip(path, noise, min_dur)
        except ClipError as exc:
            lines.append(f"{path}: FAIL — {exc}")
            problems += 1
            continue
        rows.append({"clip": str(path), **stats})
        runs = stats["runs"]
        lines.append(
            f"{path}: {stats['duration']:.2f}s, "
            f"{len(runs)} freeze run(s), "
            f"frozen {stats['freeze_total']:.2f}s in all, "
            f"worst run {stats['worst_run']:.2f}s")
        if runs:
            spans = ", ".join(
                f"{s:.2f}s +{d:.2f}s" for s, d in runs)
            lines.append(f"  runs: {spans}")
        for label, value, limit in (
                ("worst run", stats["worst_run"], max_worst),
                ("frozen total", stats["freeze_total"], max_total)):
            if limit is None:
                continue
            ok = value <= limit
            if not ok:
                problems += 1
            lines.append(
                f"  {label}: {'PASS' if ok else 'FAIL'} — "
                f"{value:.2f}s against the {limit:.2f}s limit")
    return Found(
        lines=lines, status="FAIL" if problems else "PASS",
        fields={"clips": rows, "problems": problems,
                "found": len(rows)})


def freezescan(ctx) -> tuple[str, dict]:
    a = ctx.args

    def num(name: str, default: float) -> float:
        val = getattr(a, name, None)
        return default if val is None else float(val)

    found = build_freezescan(
        [Path(str(s)) for s in (getattr(a, "clips", None) or [])],
        num("noise", -55.0), num("min_dur", 0.4),
        getattr(a, "max_worst", None), getattr(a, "max_total", None))
    ctx.out.extend(found.lines)
    return found.status, found.fields
