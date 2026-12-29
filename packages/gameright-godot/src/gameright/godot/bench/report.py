"""The bench report form (issue #1360, carried from the
demo's tools/lib/perf/bench_report.py).

`report_lines(...)` assembles the sectioned text report from a
reduction (bench.rows.reduce_rows): the title, the row path,
the present line, the HB lines, the slow shape, the slowest
hitches. `begin_run` / `finish_run` keep the run's standing
outputs under the tree's _logs/<job>/ — out.txt, err.txt and
the summary the report lines land in — the demo's log shape,
which the house's readers already know.
"""
from __future__ import annotations

import time
from pathlib import Path


def report_lines(title: str, path: Path, reduced: dict) -> list[str]:
    lines = ["== %s ==" % title, "rows: %s" % path, reduced["present"]]
    lines.extend(reduced["hb"])
    counts = reduced["shapes"]
    lines.append("slow shape: edge=%d stutter=%d spike=%d (hitches=%d)" % (
        counts["edge"], counts["stutter"], counts["spike"], reduced["hitches"]))
    for cl in reduced["clusters"]:
        lines.append("  cluster: n=%d t=%s..%s worst=%.1f ms" % (cl["n"], cl["t0"], cl["t1"], cl["worst_ms"]))
    lines.extend(reduced["medians"])
    if reduced["slowest"]:
        lines.append("slowest hitches:")
        lines.extend(reduced["slowest"])
    if reduced["fps_pct"] is not None:
        lines.append("fps_pct: %s" % reduced["fps_pct"])
    return lines


def begin_run(root: Path, job: str) -> Path:
    log_dir = root / "_logs" / job
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "started.txt").write_text(
        time.strftime("%Y-%m-%d %H:%M:%S\n"), encoding="utf-8")
    return log_dir


def finish_run(log_dir: Path, lines: list[str]) -> Path:
    summary = log_dir / "summary.txt"
    summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary
