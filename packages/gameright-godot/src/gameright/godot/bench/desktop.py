"""The desktop form (issue #1360, carried from the demo's
tools/lib/perf/run_desktop_perf.py).

The exported build, driven from OUTSIDE the game: each run
gets its own Xvfb display and an empty user dir, the engine's
--print-fps prints one `Project FPS: N (X mspf)` line a
second, and OS-level keys (xdotool) walk the declared phases.
A phase's window skips its first second; the read per phase is
the mean and worst 1-second mspf, the median across runs.
Load seconds are approximate by construction: the first
sample after the press that lands within 25% of the next
phase's median.

The demo hardcoded its build table, its phase route and its
record file; the generalized form declares all three (the
declaration's `desktop` section: builds, phases with
before/during key scripts, record). Not a gate: a comparison
instrument, read within one machine (bench.env).
"""
from __future__ import annotations

import os
import re
import shutil
import statistics
import subprocess
import time
from pathlib import Path

from . import declare, env, report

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


def _keys(display: str, script: list, run_env: dict) -> None:
    for step in script:
        if not isinstance(step, list) or not step:
            continue
        kind = step[0]
        if kind == "wait":
            time.sleep(float(step[1]))
        elif kind == "key":
            subprocess.run(["xdotool", "key", str(step[1])], env=run_env,
                           capture_output=True, timeout=30)
        elif kind == "hold":
            subprocess.run(["xdotool", "keydown", str(step[1])], env=run_env,
                           capture_output=True, timeout=30)
            time.sleep(float(step[2]) if len(step) > 2 else 1.0)
            subprocess.run(["xdotool", "keyup", str(step[1])], env=run_env,
                           capture_output=True, timeout=30)


def one_run(root: Path, binary: Path, phases: list[dict], display_no: int,
            log_dir: Path, tag: str) -> tuple[dict, dict]:
    display = ":%d" % display_no
    xvfb = subprocess.Popen(["Xvfb", display, "-screen", "0", "1920x1080x24", "-nolisten", "tcp"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run_env = dict(os.environ, DISPLAY=display,
                   XDG_DATA_HOME=str(log_dir / ("userdata-" + tag)))
    Path(run_env["XDG_DATA_HOME"]).mkdir(parents=True, exist_ok=True)
    proc = None
    windows: dict[str, tuple[float, float]] = {}
    presses: dict[str, float] = {}
    try:
        time.sleep(1.0)
        out_f = open(log_dir / ("run-%s.out" % tag), "wb")
        proc = subprocess.Popen([str(binary), "--print-fps"], cwd=root, env=run_env,
                                stdout=out_f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        t0 = time.time()
        subprocess.run(["xdotool", "search", "--name", ".", "windowactivate", "--sync"],
                       env=run_env, capture_output=True, timeout=30)
        for phase in phases:
            start = time.time() - t0
            if phase.get("load"):
                presses[phase["load"]] = start
            _keys(display, phase.get("before", []), run_env)
            w0 = time.time() - t0
            _keys(display, phase.get("during", []), run_env)
            spent = time.time() - t0 - w0
            if spent < float(phase.get("sec", 8)):
                time.sleep(float(phase.get("sec", 8)) - spent)
            windows[phase["name"]] = (w0, time.time() - t0)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
        out_f.close()
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
        xvfb.terminate()
    text = (log_dir / ("run-%s.out" % tag)).read_text(encoding="utf-8", errors="replace")
    samples = parse_samples(text, 0.0)
    stats = phase_stats(samples, windows)
    loads = {}
    phase_list = [p["name"] for p in phases]
    for load_name, press_t in presses.items():
        carrier = next(p for p in phases if p.get("load") == load_name)
        idx = phase_list.index(carrier["name"])
        entry = stats.get(carrier["name"])
        if entry:
            got = load_seconds(samples, press_t, entry["mean"])
            if got is not None:
                loads[load_name] = got
    return stats, loads


def run(root: Path, decl: dict, build_names: list[str], runs: int = 2,
        write_md: bool = False, export: bool = False,
        godot_arg: str = "") -> tuple[list[str], str, dict]:
    desk = declare.section(decl, "desktop")
    builds = desk.get("builds") or {}
    phases = desk.get("phases") or []
    if not builds or not phases:
        return (["bench desktop: the declaration's desktop section names no builds or no "
                 "phases — the form runs declared builds through declared phases"],
                "FAIL", {"found": 0})
    names = build_names or sorted(builds)
    for name in names:
        if name not in builds:
            return ["bench desktop: the declaration names no build %r" % name], "FAIL", {"found": 0}
    if not shutil.which("xdotool") or not shutil.which("Xvfb"):
        return (["bench desktop: this form drives the build with xdotool under Xvfb — "
                 "neither stands on this machine (the desktop form's declared tools)"],
                "FAIL", {"found": 0})
    log_dir = report.begin_run(root, "desktop-perf")
    lines: list[str] = []
    per_build: dict[str, dict] = {}
    all_loads: dict[str, dict] = {}
    for name in names:
        spec = builds[name]
        binary = (root / str(spec["binary"])).resolve()
        if export or not binary.exists():
            from gameright.godot.gates.runner import godot_bin

            exe = godot_bin(godot_arg or None)
            if exe is None:
                return ["bench desktop: no Godot binary stands for the export"], "FAIL", {"found": 0}
            flag = str(spec.get("export_flag", "--export-release"))
            proc = subprocess.run([str(exe), "--headless", "--path", str(root), flag,
                                   str(spec["preset"]), str(binary)],
                                  cwd=root, capture_output=True, text=True, timeout=900)
            if proc.returncode != 0:
                return ["bench desktop: export of %s failed: %s" % (name, proc.stderr[-300:])], \
                    "FAIL", {"found": 0}
        if not binary.exists():
            return ["bench desktop: build %s names no binary at %s" % (name, binary)], "FAIL", {"found": 0}
        run_stats: list[dict] = []
        run_loads: list[dict] = []
        for i in range(max(1, runs)):
            stats, loads = one_run(root, binary, phases, 91 + i, log_dir, "%s-%d" % (name, i))
            run_stats.append(stats)
            run_loads.append(loads)
        med: dict = {}
        for phase in phases:
            vals = [s[phase["name"]] for s in run_stats if phase["name"] in s]
            if vals:
                med[phase["name"]] = {"mean": round(statistics.median([v["mean"] for v in vals]), 2),
                                      "worst": round(statistics.median([v["worst"] for v in vals]), 2),
                                      "n": vals[0]["n"]}
        per_build[name] = med
        merged_loads: dict[str, float] = {}
        for loads in run_loads:
            for k, v in loads.items():
                merged_loads.setdefault(k, v)
        all_loads[name] = merged_loads
        lines.append("build %s: %s" % (name, "; ".join(
            "%s %.2f/%.2f" % (p, med[p]["mean"], med[p]["worst"]) for p in med)))
        for load_name, secs in merged_loads.items():
            lines.append("  load %s: ~%.1fs (first sample within 25%% of the phase median)"
                         % (load_name, secs))
    table = table_lines(per_build, [p["name"] for p in phases])
    lines.append("phase table (mean / worst 1 s mspf):")
    lines.extend(table)
    lines.append(env.env_line(str(decl.get("machine", ""))))
    lines.append("note: software GL under Xvfb; compare only within one machine=.")
    if write_md:
        record = desk.get("record")
        if not record:
            lines.append("no record file declared — the table stands in the run's summary only")
        else:
            target = root / str(record)
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "a", encoding="utf-8") as f:
                f.write("\n### %s\n\n%s\n\n%s\n" % (time.strftime("%Y-%m-%d %H:%M"),
                                                   lines[-2], "\n".join(table)))
            lines.append("table appended to %s" % target)
    report.finish_run(log_dir, lines)
    return lines, "INFO", {"found": 1, "builds": len(per_build), "log": str(log_dir)}
