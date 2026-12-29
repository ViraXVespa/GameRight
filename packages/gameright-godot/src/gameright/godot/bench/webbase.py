"""The web form's baseline half (issue #1360): the
threshold table and the WORSE comparison, the health form,
the stuck-shot read, the flow asserts, and the median-of-N
reduction — the pure half of bench.web, split out so each
file stands under the tree's file cap."""
from __future__ import annotations

import statistics
from pathlib import Path

from . import weblib

# metric -> (direction, max worse %, min absolute change)
THRESHOLDS = {
    "load_ms": ("up", 40, 1500), "init_ms": ("up", 50, 1000),
    "avg_frame_ms": ("up", 30, 5), "p95_frame_ms": ("up", 40, 10),
    "long_frames": ("up", 60, 5), "heap_mb": ("up", 60, 40),
    "wasm_mem_mb": ("up", 10, 16), "transfer_mb": ("up", 5, 0.5),
    "page_errors": ("up", 0, 1), "avg_fps": ("down", 30, 3),
}


def worse_lines(base_flows: dict, cur_flows: dict, max_worse_pct: float | None = None) -> list[str]:
    out = []
    for name, cur in sorted(cur_flows.items()):
        base = base_flows.get(name)
        if not base:
            continue
        for metric, (direction, pct, floor) in THRESHOLDS.items():
            if max_worse_pct is not None:
                pct = max_worse_pct
            b, c = base.get(metric), cur.get(metric)
            if b is None or c is None:
                continue
            delta = (c - b) if direction == "up" else (b - c)
            if delta <= 0:
                continue
            rel = (delta / b * 100) if b else float("inf")
            if delta > floor and rel > pct:
                out.append("WORSE %s.%s: %s -> %s (+%s, %.0f%% over; bar %s%% / %s)"
                           % (name, metric, b, c, delta, rel, pct, floor))
    return out


def health(rep: dict, spec: dict) -> list[str]:
    """INVALID grounds for one flow's report. Structural
    checks in code; the subject's own field thresholds from
    its declaration (play_expect / play_limits)."""
    bad = []
    if spec.get("playtest"):
        play = rep.get("play")
        if not play:
            return ["no play result"]
        expect = spec.get("play_expect", {"end_cond": "interrupted playtest"})
        for field_name, want in expect.items():
            if play.get(field_name) != want:
                bad.append("%s reads %r, expected %r" % (field_name, play.get(field_name), want))
        for field_name, bounds in spec.get("play_limits", {}).items():
            value = play.get(field_name)
            if not isinstance(value, (int, float)):
                bad.append("%s missing from the play result" % field_name)
                continue
            if "min" in bounds and value < bounds["min"]:
                bad.append("%s %s under its declared floor %s" % (field_name, value, bounds["min"]))
            if "max" in bounds and value > bounds["max"]:
                bad.append("%s %s over its declared bound %s" % (field_name, value, bounds["max"]))
        if play.get("time_scale") not in (None, 1.0):
            bad.append("time_scale %s is not 1.0" % play.get("time_scale"))
        stall_bound = float(spec.get("max_stall_ms", 1500))
        stalls = [p.get("max_ms", 0) for p in rep.get("phases", {}).values()]
        if stalls and max(stalls) > stall_bound:
            bad.append("a frame stall of %.0f ms stands over the %.0f ms bound"
                       % (max(stalls), stall_bound))
    if rep.get("errors"):
        bad.append("%d console/page error(s)" % len(rep["errors"]))
    return bad


def stuck_lines(rep: dict, spec: dict) -> list[str]:
    """expect_change shot pairs whose frames barely differ are
    a stuck game wearing a running bench's clothes."""
    out = []
    for pair in spec.get("expect_change", []):
        a = weblib.shot_mean(Path(rep["shots"][pair[0]])) if pair[0] in rep.get("shots", {}) else None
        b = weblib.shot_mean(Path(rep["shots"][pair[1]])) if pair[1] in rep.get("shots", {}) else None
        if a is not None and b is not None and abs(a - b) / max(a, 1) < 0.10:
            out.append("STUCK %s: shots %s/%s barely differ (mean %.1f vs %.1f)"
                       % (rep["name"], pair[0], pair[1], a, b))
    return out


def flow_asserts(rep: dict, spec: dict) -> list[str]:
    totals = weblib.flow_totals(rep)
    out = []
    for metric, bound in spec.get("assert", {}).items():
        value = totals.get(metric)
        if value is None or value > bound:
            out.append("ASSERT %s.%s: %s over its declared max %s" % (rep["name"], metric, value, bound))
    for phase_name, bounds in spec.get("assert_phase", {}).items():
        phase = rep.get("phases", {}).get(phase_name, {})
        for metric, bound in bounds.items():
            value = phase.get(metric)
            if value is None or value > bound:
                out.append("ASSERT %s phase %s.%s: %s over its declared max %s"
                           % (rep["name"], phase_name, metric, value, bound))
    return out


def median_report(reps: list[dict]) -> dict:
    if len(reps) == 1:
        return reps[0]
    keys = reps[0].keys()
    out: dict = {}
    for key in keys:
        vals = [r.get(key) for r in reps]
        if all(isinstance(v, (int, float)) for v in vals):
            out[key] = statistics.median(vals)
        elif key == "phases":
            names = vals[0].keys()
            out[key] = {}
            for pname in names:
                stats = {}
                for skey in vals[0][pname]:
                    sv = [v[pname].get(skey) for v in vals]
                    stats[skey] = statistics.median(sv) if all(
                        isinstance(x, (int, float)) for x in sv) else sv[0]
                out[key] = {**out[key], pname: stats}
        else:
            out[key] = vals[0]
    return out


