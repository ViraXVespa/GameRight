"""The frame bench (issue #1360, carried from the demo's
tools/lib/perf/run_hub_bench.py).

One declared frame subject, two legs: the game runs its own
bench flag and writes hitch rows; the machinery reads the rows
back through bench.rows and judges them by the report form and
the fps bar.

  desktop leg — the game itself, windowed, on a fresh user dir
    (a warm save can mask a cold hitch; the run refuses to
    reuse one). Headless is refused as a frame reading: it
    measures a different thing.
  web leg — bench.frameweb: the export in a headed browser.

The subject's flag, extra args, query and split keys are the
declaration's (bench.declare); the game's own rows are the
subject's.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from gameright.godot.gates.runner import godot_bin

from . import declare, env, report, rows

GUI_HEAD = ["--rendering-driver", "opengl3", "--audio-driver", "Dummy"]


def fresh_user_dir(root: Path, job: str, wipe: bool = False) -> Path:
    """Point the engine's user dir at a fresh folder for this
    run (APPDATA on Windows, XDG_DATA_HOME elsewhere) so the
    bench never reads a warm save."""
    fresh = root / "_logs" / job / "userdata"
    if wipe and fresh.exists():
        shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir(parents=True, exist_ok=True)
    return fresh


def user_dir_env(fresh: Path) -> dict:
    if sys.platform.startswith("win"):
        return {"APPDATA": str(fresh)}
    return {"XDG_DATA_HOME": str(fresh)}


def run_game(root: Path, argv: list[str], log_dir: Path, timeout: int,
             extra_env: dict | None = None) -> dict:
    """Launch the game, streaming its output to the run's log
    files; a timeout kills the run's own process only."""
    out_path, err_path = log_dir / "out.txt", log_dir / "err.txt"
    run_env = dict(os.environ)
    run_env.update(extra_env or {})
    start = time.time()
    with open(out_path, "wb") as out_f, open(err_path, "wb") as err_f:
        proc = subprocess.Popen(argv, cwd=root, stdout=out_f, stderr=err_f,
                                env=run_env, stdin=subprocess.DEVNULL)
        try:
            code = proc.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            proc.kill()
            code = proc.wait()
            timed_out = True
    ms = int((time.time() - start) * 1000)
    return {"code": code, "timed_out": timed_out, "ms": ms,
            "out": out_path.read_text(encoding="utf-8", errors="replace"),
            "err": err_path.read_text(encoding="utf-8", errors="replace"),
            "out_path": out_path, "err_path": err_path}


def hb_path(text: str) -> Path | None:
    for line in text.splitlines():
        if line.startswith("HB:") and "path=" in line:
            return Path(line.split("path=", 1)[1].split()[0])
    return None


def script_errors(text: str) -> list[str]:
    return [ln.strip()[:200] for ln in text.splitlines() if ln.startswith("SCRIPT ERROR")][:8]


def desktop_leg(root: Path, decl: dict, name: str, godot_arg: str = "",
                display: bool = False) -> tuple[list[str], str, dict]:
    subj = declare.subject(decl, name)
    exe = godot_bin(godot_arg or None)
    if exe is None:
        return (["bench frame %s: no Godot binary stands (--godot, $GODOT_BIN, PATH, "
                 "or the pinned install) — a machine without Godot is not a failure "
                 "of the tree" % name], "FAIL", {"found": 0})
    job = "frame-" + name
    log_dir = report.begin_run(root, job)
    fresh = fresh_user_dir(root, job, wipe=True)
    argv = [str(exe), "--path", str(root), *GUI_HEAD,
            "--", str(subj["flag"]), *[str(a) for a in subj.get("args", [])]]
    if display and not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        argv = ["xvfb-run", "-a", *argv]
    run = run_game(root, argv, log_dir, int(subj.get("timeout_sec", 240)),
                   user_dir_env(fresh))
    lines = ["bench frame %s (desktop leg): %s in %.1fs" % (
        name, "TIMEOUT" if run["timed_out"] else "exit %s" % run["code"], run["ms"] / 1000)]
    fails = []
    if run["timed_out"]:
        fails.append("the run timed out")
    errors = script_errors(run["out"] + "\n" + run["err"])
    for err in errors:
        fails.append("script error: " + err)
    path = hb_path(run["out"])
    reduced = None
    if path is None:
        fails.append("no HB line with a rows path in the run's output — the subject "
                     "did not report its bench rows")
    else:
        reduced = rows.reduce_rows(rows.read_rows(path), list(subj.get("split_keys", [])))
        lines.extend(report.report_lines("frame bench: " + name, path, reduced))
        bar = rows.fps_fail(reduced["fps_pct"])
        if bar:
            fails.append(bar)
        if not any("ok=1" in ln for ln in reduced["hb"]):
            fails.append("no HB line reads ok=1")
    lines.append(env.env_line(str(decl.get("machine", "")), godot=env.godot_version(str(exe))))
    for fail in fails:
        lines.append("FAIL " + fail)
    report.finish_run(log_dir, lines)
    fields = {"found": 0 if fails else 1, "subject": name, "leg": "desktop",
              "log": str(log_dir)}
    if reduced is not None and reduced["fps_pct"] is not None:
        fields["fps_pct"] = reduced["fps_pct"]
    return lines, ("FAIL" if fails else "PASS"), fields
