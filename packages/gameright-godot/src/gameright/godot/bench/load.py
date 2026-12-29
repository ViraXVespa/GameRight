"""The load form (issue #1360, carried from the demo's
tools/lib/perf/run_load_timing.py).

A declared timing leg runs the subject's own flag headless;
the subject answers with `LOAD:` lines — one `total_ms`, one
`ok=true`, and a mark row per step (`mark=<name> t=<ms>
dt=<ms>`). The form fails on a timeout, a non-zero exit,
script errors, a missing total, or ok not true, and names the
slowest marks in the result. The legs are the declaration's
(`loads` section: flag, title, timeout_sec).
"""
from __future__ import annotations

import re
from pathlib import Path

from gameright.godot.gates.runner import _run_godot, godot_bin

from . import declare, report

MARK_RE = re.compile(r"mark=(\S+) t=([0-9.]+) dt=([0-9.]+)")


def parse_loads(text: str) -> tuple[float | None, bool, list[tuple[str, float, float]]]:
    total = None
    ok = False
    marks: list[tuple[str, float, float]] = []
    for line in text.splitlines():
        if "LOAD:" not in line:
            continue
        body = line.split("LOAD:", 1)[1]
        m = re.search(r"total_ms=([0-9.]+)", body)
        if m:
            total = float(m.group(1))
        if "ok=true" in body:
            ok = True
        mm = MARK_RE.search(body)
        if mm:
            marks.append((mm.group(1), float(mm.group(2)), float(mm.group(3))))
    return total, ok, marks


def script_errors(text: str) -> list[str]:
    return [ln.strip()[:200] for ln in text.splitlines()
            if ln.startswith(("SCRIPT ERROR", "ERROR:"))][:8]


def run_leg(root: Path, decl: dict, name: str, godot_arg: str = "") -> tuple[list[str], str, dict]:
    leg = declare.load_leg(decl, name)
    exe = godot_bin(godot_arg or None)
    if exe is None:
        return (["bench load %s: no Godot binary stands (--godot, $GODOT_BIN, PATH, or "
                 "the pinned install)" % name], "FAIL", {"found": 0})
    log_dir = report.begin_run(root, "load-" + name)
    run = _run_godot(exe, root, ["--headless", "--path", str(root), "--",
                                 str(leg["flag"]), *[str(a) for a in leg.get("args", [])]],
                     int(leg.get("timeout_sec", 300)))
    text = run.text
    total, ok, marks = parse_loads(text)
    lines = ["bench load %s (%s): %s, wall %.1fs" % (
        name, leg.get("title", name), run.status, run.ms / 1000)]
    fails = []
    if run.timed_out:
        fails.append("the leg timed out")
    if run.exit_code not in (0, None):
        fails.append("the leg exited %s" % run.exit_code)
    for err in script_errors(text):
        fails.append("script error: " + err)
    if total is None:
        fails.append("no LOAD: total_ms line in the leg's output")
    if not ok:
        fails.append("no LOAD: ok=true line — the leg did not finish its own read")
    if total is not None:
        lines.append("total_ms: %.0f over %d marks" % (total, len(marks)))
    for mark_name, t, dt in sorted(marks, key=lambda m: -m[2])[:6]:
        lines.append("  slowest mark %s: dt %.0f ms (t=%.0f)" % (mark_name, dt, t))
    for fail in fails:
        lines.append("FAIL " + fail)
    report.finish_run(log_dir, lines)
    fields = {"found": 0 if fails else 1, "leg": name, "log": str(log_dir)}
    if total is not None:
        fields["total_ms"] = total
    return lines, ("FAIL" if fails else "PASS"), fields
