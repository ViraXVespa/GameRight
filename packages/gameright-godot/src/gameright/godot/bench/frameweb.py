"""The frame bench's web leg (issue #1360, carried from the
demo's tools/lib/perf/run_hub_bench.py web half).

The subject's declared web export runs in a headed browser at
device pixels while the hitch sink serves its site folder and
takes its rows; the leg waits for the game's own bench row,
then reduces the run's rows exactly as the desktop leg does.

The frame-cap discipline carries whole: the browser launches
with its frame cap and GPU vsync ON. The uncap flags
(--disable-frame-rate-limit, --disable-gpu-vsync) are refused
if they would be passed — they drop present back-pressure and
bugchecked the demo box's GPU; a leg that wants them is not
this form. (The advisory web form launches headless and uncaps
on purpose; each form's discipline is its own, stated in its
own module.)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import declare, env, frame, hitch, report, rows
from .weblib import find_browser, playwright_missing

REFUSED_FLAGS = ("--disable-frame-rate-limit", "--disable-gpu-vsync")


def export_site(root: Path, decl: dict, name: str, godot_arg: str = "") -> tuple[Path | None, list[str]]:
    """Export the subject's declared web build into a fresh
    site folder (a fresh folder per run: the same path on a
    port is the service worker's scope)."""
    from gameright.godot.gates.runner import godot_bin

    subj = declare.subject(decl, name)
    web = subj.get("web_export") or {}
    preset = str(web.get("preset", "Web"))
    site = root / "_out" / ("web-bench-" + name)
    if site.exists():
        shutil.rmtree(site, ignore_errors=True)
    site.mkdir(parents=True, exist_ok=True)
    exe = godot_bin(godot_arg or None)
    if exe is None:
        return None, ["no Godot binary stands for the web export"]
    flag = "--export-debug" if web.get("debug", True) else "--export-release"
    run = frame.run_game(root, [str(exe), "--headless", "--path", str(root), flag,
                                preset, str(site / "index.html")],
                         report.begin_run(root, "frame-export-" + name),
                         int(web.get("timeout_sec", 600)))
    if run["timed_out"] or run["code"] != 0 or not (site / "index.html").exists():
        return None, ["the web export did not produce a site (exit %s%s)"
                      % (run["code"], ", timed out" if run["timed_out"] else "")]
    return site, []


def clear_gpu_shader_cache(profile: Path) -> None:
    """A warm GPU shader cache reports the cached number, not
    the run's: clear the profile's GPU caches before a run."""
    for sub in ("GPUCache", "GrShaderCache", "ShaderCache"):
        target = profile / "Default" / sub
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)


def wait_for_bench_row(log_root: Path, run_name: str, starter_pid: int,
                       deadline_s: float) -> dict | None:
    """Wait until the sink holds the run's bench row. A sink
    still growing moves the deadline forward (up to +180 s):
    a slow first frame is not a dead run. The starter process
    exiting is not the window dying — the profile's browser
    processes are the liveness read."""
    deadline = time.time() + deadline_s
    hard = deadline + 180
    last_count = -1
    while time.time() < deadline:
        got = hitch.rows(log_root, run_name)
        bench = rows.bench_row(got)
        if bench is not None:
            return bench
        if len(got) != last_count:
            last_count = len(got)
            deadline = min(hard, time.time() + 30)
        if not _profile_alive(starter_pid):
            return None
        time.sleep(2)
    return None


def _profile_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _own_display():
    """The headed leg needs a display: where none stands and
    Xvfb does, stand one for the run (the desktop form's own
    shape) and set DISPLAY for the browser launch. Returns
    (process or None, previous DISPLAY)."""
    if os.environ.get("DISPLAY") or not shutil.which("Xvfb"):
        return None, os.environ.get("DISPLAY")
    proc = subprocess.Popen(["Xvfb", ":97", "-screen", "0", "1920x1080x24",
                             "-nolisten", "tcp"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    previous = os.environ.get("DISPLAY")
    os.environ["DISPLAY"] = ":97"
    time.sleep(0.7)
    return proc, previous


def web_leg(root: Path, decl: dict, name: str, site_arg: str = "",
            godot_arg: str = "", extra_flags: tuple[str, ...] = ()) -> tuple[list[str], str, dict]:
    for flag in extra_flags:
        if flag in REFUSED_FLAGS:
            return (["bench frame %s (web leg): refused flag %s — the frame form keeps the "
                     "browser's frame cap and GPU vsync on; the uncap flags drop present "
                     "back-pressure" % (name, flag)], "FAIL", {"found": 0})
    missing = playwright_missing()
    if missing:
        return (["bench frame %s (web leg): %s" % (name, missing)], "FAIL", {"found": 0})
    browser = find_browser()
    if browser is None:
        return (["bench frame %s (web leg): no Edge/Chrome/Chromium stands on this "
                 "machine" % name], "FAIL", {"found": 0})
    subj = declare.subject(decl, name)
    job = "frame-web-" + name
    log_dir = report.begin_run(root, job)
    if site_arg:
        site = (root / site_arg).resolve()
        export_lines: list[str] = []
    else:
        site, export_lines = export_site(root, decl, name, godot_arg)
    if site is None:
        return export_lines, "FAIL", {"found": 0}
    sink_log = root / "_logs" / "web-perf"
    port = 8971
    sink = subprocess.Popen(
        [sys.executable, "-m", "gameright.godot.bench.hitch", str(site), str(port),
         str(sink_log), declare.hitch_path(decl)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    profile = root / "_logs" / job / "profile"
    if profile.exists():
        shutil.rmtree(profile, ignore_errors=True)
    profile.mkdir(parents=True, exist_ok=True)
    clear_gpu_shader_cache(profile)
    query = str(subj.get("query", ""))
    url = "http://127.0.0.1:%d/index.html%s" % (port, ("?" + query) if query else "")
    lines = ["bench frame %s (web leg): %s" % (name, url)]
    fails: list[str] = []
    reduced = None
    xvfb, previous_display = _own_display()
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            ctx = pw.chromium.launch_persistent_context(
                str(profile), executable_path=str(browser), headless=False,
                args=["--start-fullscreen", "--mute-audio", *extra_flags],
                viewport=None)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(url)
            bench = wait_for_bench_row(sink_log, "run1", os.getpid(),
                                       float(subj.get("timeout_sec", 240)))
            if bench is None:
                fails.append("no bench row reached the hitch sink")
            else:
                got = hitch.rows(sink_log, "run1")
                reduced = rows.reduce_rows(got, list(subj.get("split_keys", [])))
                lines.extend(report.report_lines("frame bench (web): " + name,
                                                 sink_log / "hitch.jsonl", reduced))
                bar = rows.fps_fail(reduced["fps_pct"])
                if bar:
                    fails.append(bar)
            ctx.close()
    except Exception as exc:  # the browser leg's own failures are the run's
        fails.append("the browser leg failed: %s" % exc)
    finally:
        sink.terminate()
        if xvfb is not None:
            xvfb.terminate()
            if previous_display is None:
                os.environ.pop("DISPLAY", None)
            else:
                os.environ["DISPLAY"] = previous_display
    lines.append(env.env_line(str(decl.get("machine", "")), browser=browser.name))
    for fail in fails:
        lines.append("FAIL " + fail)
    report.finish_run(log_dir, lines)
    fields = {"found": 0 if fails else 1, "subject": name, "leg": "web", "log": str(log_dir)}
    if reduced is not None and reduced["fps_pct"] is not None:
        fields["fps_pct"] = reduced["fps_pct"]
    return lines, ("FAIL" if fails else "PASS"), fields
