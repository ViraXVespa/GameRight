"""The desktop form's derivations (issue #1360): the
--print-fps sample parse, the per-phase windows, the load
derivation, and the phase table — the pure half of
bench.desktop, split out so each file stands under the
tree's file cap."""
from __future__ import annotations

import re
import statistics

FPS_RE = re.compile(r"Project FPS: (\d+) \(([0-9.]+) mspf\)")


def parse_samples(text: str, t0: float) -> list[tuple[float, float]]:
    """(offset seconds, mspf) per printed FPS line, in order —
    the engine prints one a second, so offsets step by ~1 s
    from the first line's arrival."""
    out = []
    lines = [ln for ln in text.splitlines() if "Project FPS:" in ln]
    for i, ln in enumerate(lines):
        m = FPS_RE.search(ln)
        if m:
            out.append((float(i), float(m.group(2))))
    return out


def phase_stats(samples: list[tuple[float, float]], windows: dict[str, tuple[float, float]]) -> dict:
    out = {}
    for name, (start, end) in windows.items():
        vals = [m for t, m in samples if start + 1 <= t < end]
        if vals:
            out[name] = {"mean": round(statistics.mean(vals), 2), "worst": round(max(vals), 2), "n": len(vals)}
    return out


def load_seconds(samples: list[tuple[float, float]], press_t: float,
                 phase_median: float) -> float | None:
    """The first sample at/after the press within 25% of the
    following phase's median marks the load's end."""
    for t, m in samples:
        if t >= press_t and abs(m - phase_median) <= 0.25 * phase_median:
            return round(t - press_t, 1)
    return None


def table_lines(per_build: dict[str, dict], phase_names: list[str]) -> list[str]:
    lines = ["| Phase | " + " | ".join(per_build) + " |",
             "|---|" + "---|" * len(per_build)]
    for phase in phase_names:
        cells = []
        for build, stats in per_build.items():
            entry = stats.get(phase)
            cells.append("%.2f / %.2f" % (entry["mean"], entry["worst"]) if entry else "—")
        lines.append("| %s | %s |" % (phase, " | ".join(cells)))
    return lines


