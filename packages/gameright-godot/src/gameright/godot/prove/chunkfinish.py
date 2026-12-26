"""`prove chunk-finish`: finish an unused-sweep chunk by running every verify phase the change set needs.

Restored from the demo's check chunk-finish and generalized to Python as
well as GDScript. The changed set is `git diff BASE` plus untracked files.
Phases: the unused sweep (chunk view when --paths), script-cap and gd-load
when live .gd changed, file-cap when .py changed, code-map check when
scripts or packages changed, and prove unless --no-prove. A failing phase
reruns once before it counts. With --plan-out and every phase green, the
chunk's plan block is written. Never commits.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

FATAL = re.compile(r"SCRIPT ERROR|Traceback|^FAIL\b|\bFAIL\s|^error:|RESULT FAIL", re.M)


def _git(root: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def default_base(root: Path) -> str:
    for ref in ("origin/main", "main"):
        if _git(root, "rev-parse", "--verify", "-q", ref).strip():
            return ref
    return "HEAD"


def changed(root: Path, base: str) -> list[str]:
    names = _git(root, "diff", "--name-only", base).splitlines() + _git(root, "ls-files", "--others", "--exclude-standard").splitlines()
    return sorted({n.strip() for n in names if n.strip()})


def phases(root: Path, base: str, files: list[str], paths, baseline, no_prove: bool) -> list[tuple[str, list[str]]]:
    g = [sys.executable, "-m", "gameright"]
    here = lambda f: (root / f).is_file()
    gd = [f for f in files if f.endswith(".gd") and here(f)]
    py = [f for f in files if f.endswith(".py")]
    sweep = g + ["prove", "unused"] + (["--paths", *paths] if paths else []) + (["--baseline", baseline] if baseline else [])
    out = [("sweep", sweep)]
    if gd:
        out.append(("script-cap", g + ["prove", "script-cap"]))
        out.append(("gd-load", g + ["prove", "gd-load", "--files", *gd]))
    if py:
        out.append(("file-cap", g + ["prove", "file-cap"]))
    if any(f.startswith(("scripts/", "packages/")) for f in files):
        out.append(("code-map", g + ["doc", "code-map", "check"]))
    if not no_prove:
        out.append(("prove", g + ["prove", "prove"]))
    return out


def run_phase(root: Path, cmd: list[str]) -> tuple[bool, str, float]:
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=900)
        text, ok = (p.stdout or "") + (p.stderr or ""), p.returncode == 0
    except subprocess.TimeoutExpired:
        text, ok = "timeout after 900s", False
    return ok, text, time.perf_counter() - t0


def fatal(text: str) -> str:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    hits = [ln for ln in lines if FATAL.search(ln)]
    return (hits[0] if hits else (lines[-1] if lines else "no output")).strip()[:240]


def result_of(text: str) -> str:
    return next((ln for ln in reversed(text.splitlines()) if ln.startswith("RESULT ")), "")[:200]


def chunk_finish_cmd(ctx) -> tuple[str, dict]:
    from gameright.core.found import _root

    args = ctx.args
    root = _root(ctx)
    paths = list(getattr(args, "paths", None) or [])
    baseline = getattr(args, "baseline", None) or None
    plan_out = getattr(args, "plan_out", None) or None
    chunk = getattr(args, "chunk", None) or None
    if not root.is_dir():
        ctx.out.line(f"root not found: {root}. Nothing was run.")
        return "FAIL", {"error": "root-missing"}
    if plan_out and not (chunk and paths):
        ctx.out.line("--plan-out needs --chunk N and --paths. Nothing was run.")
        return "FAIL", {"error": "needs-chunk-paths"}
    if baseline and not paths:
        ctx.out.line("--baseline needs --paths. Nothing was run.")
        return "FAIL", {"error": "needs-paths"}
    base = getattr(args, "base", None) or default_base(root)
    files = changed(root, base)
    ctx.out.line(f"base={base} changed={len(files)}")
    failed = []
    todo = phases(root, base, files, paths, baseline, bool(getattr(args, "no_prove", False)))
    for name, cmd in todo:
        ok, text, secs = run_phase(root, cmd)
        note = ""
        if not ok:
            first = fatal(text)
            ok, text, more = run_phase(root, cmd)
            secs += more
            note = f" (rerun {'PASS: first run failed: ' + first if ok else 'also failed'})"
        ctx.out.line(f"{'PASS' if ok else 'FAIL'} {secs:6.1f}s {name}{note} :: {result_of(text) or ' '.join(cmd[3:])}")
        if not ok:
            failed.append(name)
            ctx.out.line(f"  fatal: {fatal(text)}")
    if plan_out and not failed:
        cmd = [sys.executable, "-m", "gameright", "prove", "unused", "--paths", *paths,
               "--plan-out", plan_out, "--chunk", str(chunk)] + (["--baseline", baseline] if baseline else [])
        ok, text, _s = run_phase(root, cmd)
        ctx.out.line(f"{'PASS' if ok else 'FAIL'} plan block -> {plan_out} :: {result_of(text)}")
        if not ok:
            failed.append("plan")
    return ("FAIL" if failed else "PASS"), {"phases": len(todo), "failed": ",".join(failed) or 0, "changed": len(files)}
