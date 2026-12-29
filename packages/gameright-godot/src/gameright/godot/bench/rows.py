"""Hitch-row reading and reduction (issue #1360, carried from
the demo's tools/lib/perf/run_hub_bench.py shared halves).

Rows are JSON objects, one per line, from the subject's own
logging: `ev` names the kind — "bench" (the run's summary row),
"hitch" (one hitch: t, dt_ms and the subject's per-key splits),
"hb" (the run's HB lines, carried as text). The reduction reads
the latest bench generation only (a stale run's rows in the
same file are not this run's), classifies each hitch's shape
against the display's refresh interval, finds the sustained
clusters, and takes the median run line per split key.

The demo's fixed split-key list named its game's own systems;
here the machinery carries the timing keys every row shape
shares, and a subject's further keys come from its declaration
(the subject's `split_keys`).
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

PRESENT_KEYS = ("vsync", "max_fps", "refresh_hz", "paced", "renderer", "win_w", "win_h", "screen_w", "screen_h",
               "dt_p50_ms", "dt_p95_ms")

CORE_SPLIT_KEYS = ("script_ms", "process_ms", "physics_ms", "draw_ms", "present_ms", "idle_ms", "nav_ms",
                   "input_ms", "audio_ms", "anim_ms", "phys_ms", "render_ms", "cpu_ms", "gpu_ms")

HB_MARKERS = (" ok=", " frames=", " dt=", " max_frame=", " shape=", " fps=", " wall=", " path=", " run=", " fps_pct=")


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def latest_gen(rows: list[dict]) -> tuple[list[dict], int | None]:
    """Only the newest generation's rows (the subject stamps a
    fresh bench_gen per run; older rows in the file are an older
    run's evidence, not this run's). A row carrying no stamp is
    the run's own — a subject that stamps generations stamps
    all of its rows."""
    gens = [r.get("bench_gen") for r in rows if r.get("ev") == "bench" and isinstance(r.get("bench_gen"), int)]
    if not gens:
        return rows, None
    newest = max(gens)
    return [r for r in rows if r.get("bench_gen") in (None, newest)], newest


def bench_row(rows: list[dict]) -> dict | None:
    for row in rows:
        if row.get("ev") == "bench":
            return row
    return None


def present_line(row: dict | None) -> str:
    """The one line naming how frames were presented. A missing
    key prints `?` — the reading is incomplete, never guessed."""
    if not row:
        return "present: (no bench row)"
    missing = [k for k in PRESENT_KEYS if k not in row]
    parts = [
        "vsync=%s" % row.get("vsync", "?"), "max_fps=%s" % row.get("max_fps", "?"),
        "refresh_hz=%s" % row.get("refresh_hz", "?"), "paced=%s" % row.get("paced", "?"),
        "renderer=%s" % row.get("renderer", "?"),
        "win=%sx%s" % (row.get("win_w", "?"), row.get("win_h", "?")),
        "screen=%sx%s" % (row.get("screen_w", "?"), row.get("screen_h", "?")),
        "dt_p50_ms=%s" % row.get("dt_p50_ms", "?"), "dt_p95_ms=%s" % row.get("dt_p95_ms", "?"),
    ]
    if "pt_p50_ms" in row:
        parts.append("pt_p50_ms=%s" % row["pt_p50_ms"])
    line = "present: " + " ".join(parts)
    if missing:
        line += "  (missing: %s)" % ", ".join(missing)
    return line


def hb_lines(rows: list[dict]) -> list[str]:
    out = []
    for row in rows:
        if row.get("ev") == "hb" and row.get("line"):
            out.append("HB " + str(row["line"]))
    return out


def classify(hitches: list[dict], refresh_hz: float) -> dict:
    """Shapes against the refresh interval: a frame at the
    interval's own edge is vsync pacing (edge), two or more
    intervals is a stutter, 100 ms or more is a spike. Paused
    and bar rows are not shapes."""
    interval = 1000.0 / refresh_hz if refresh_hz else 16.7
    shapes = {"edge": 0, "stutter": 0, "spike": 0}
    shaped = []
    for h in hitches:
        dt = float(h.get("dt_ms", 0))
        if h.get("paused") or h.get("kind") == "bar":
            continue
        if dt >= 100.0:
            shape = "spike"
        elif dt >= 2 * interval - 0.5:
            shape = "stutter"
        elif dt >= interval - 1.0:
            shape = "edge"
        else:
            continue
        shapes[shape] += 1
        shaped.append((shape, h))
    return {"counts": shapes, "shaped": shaped, "interval_ms": interval}


def clusters(shaped: list[tuple[str, dict]]) -> list[dict]:
    """Sustained runs: four or more shaped hitches in a row,
    split on a frame gap over two or a time gap over 0.35 s."""
    out = []
    cur: list[dict] = []

    def flush():
        if len(cur) >= 4:
            out.append({"n": len(cur), "t0": cur[0].get("t"), "t1": cur[-1].get("t"),
                        "worst_ms": max(float(h.get("dt_ms", 0)) for h in cur)})

    prev = None
    for _shape, h in shaped:
        if prev is not None:
            gap_frames = (h.get("frame", 0) or 0) - (prev.get("frame", 0) or 0)
            gap_t = float(h.get("t", 0)) - float(prev.get("t", 0))
            if gap_frames > 2 or gap_t > 0.35:
                flush()
                cur = []
        cur.append(h)
        prev = h
    flush()
    return out


def median_lines(shaped: list[tuple[str, dict]], split_keys: list[str]) -> list[str]:
    """One median line per split key, over the shaped hitches
    carrying it — where the time went, at the median."""
    lines = []
    keys = [k for k in dict.fromkeys([*CORE_SPLIT_KEYS, *split_keys])]
    for key in keys:
        vals = [float(h[key]) for _s, h in shaped if isinstance(h.get(key), (int, float))]
        if vals:
            lines.append("  median %s: %.1f ms (n=%d)" % (key, statistics.median(vals), len(vals)))
    return lines


def slowest(shaped: list[tuple[str, dict]], limit: int = 8) -> list[str]:
    ordered = sorted(shaped, key=lambda p: float(p[1].get("dt_ms", 0)), reverse=True)[:limit]
    lines = []
    for shape, h in ordered:
        lines.append("  %s dt=%.1f ms t=%s frame=%s" % (shape, float(h.get("dt_ms", 0)), h.get("t"), h.get("frame")))
    return lines


def reduce_rows(rows: list[dict], split_keys: list[str] | None = None) -> dict:
    """The whole reduction over one run's rows: the present
    line, the HB lines, the shape counts and lines, the
    clusters, the medians, the slowest — the report form's
    material, and the frame form's verdict inputs."""
    rows, gen = latest_gen(rows)
    bench = bench_row(rows)
    hitches = [r for r in rows if r.get("ev") == "hitch"]
    refresh = float(bench.get("refresh_hz") or 60) if bench else 60.0
    shaped = classify(hitches, refresh)
    fps_pct = bench.get("fps_pct") if bench else None
    return {
        "bench": bench, "gen": gen, "present": present_line(bench), "hb": hb_lines(rows),
        "shapes": shaped["counts"], "shaped": shaped["shaped"],
        "clusters": clusters(shaped["shaped"]),
        "medians": median_lines(shaped["shaped"], split_keys or []),
        "slowest": slowest(shaped["shaped"]),
        "fps_pct": fps_pct, "hitches": len(hitches),
    }


def fps_fail(fps_pct) -> str | None:
    """The frame form's one bar: frames at or under zero is no
    reading at all; under 99% of frames at pace fails."""
    if fps_pct is None:
        return "no fps_pct in the bench row — the run made no frame reading"
    if float(fps_pct) <= 0:
        return "fps_pct reads 0 — the run made no frames"
    if float(fps_pct) < 99.0:
        return "fps_pct %.1f under the 99%% bar" % float(fps_pct)
    return None
