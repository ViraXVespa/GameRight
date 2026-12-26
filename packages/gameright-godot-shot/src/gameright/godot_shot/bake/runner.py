"""Run declared bake steps and judge what they wrote."""
from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

SKIP = {".git", "_logs"}


def snapshot(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for name in filenames:
            p = Path(dirpath) / name
            try:
                out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                out[p.relative_to(root).as_posix()] = "unreadable"
    return out


def select(steps: list[dict], name: str | None, group: str | None, every: bool) -> tuple[list[dict], str | None]:
    if every:
        return steps, None
    if group:
        picked = [s for s in steps if s.get("group") == group]
        return picked, None if picked else f"no bake step is in group {group!r}. Nothing was run."
    if name:
        picked = [s for s in steps if s["name"] == name]
        return picked, None if picked else f"no bake step named {name!r}; steps: {', '.join(s['name'] for s in steps)}. Nothing was run."
    return [], "name one step, --group NAME, or --all. Nothing was run."


def run_step(root: Path, step: dict, timeout: float = 900) -> tuple[bool, list[str]]:
    missing = [i for i in step["inputs"] if not (root / i).is_file()]
    if missing:
        return False, [f"FAIL {step['name']}: input missing: {', '.join(missing)}. The step was not run."]
    before = snapshot(root)
    try:
        p = subprocess.run(step["argv"], cwd=root, capture_output=True, text=True, timeout=timeout)
        code, text = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        code, text = None, f"timeout after {timeout:g}s"
    except OSError as exc:
        code, text = None, f"could not start: {exc}"
    after = snapshot(root)
    outputs = set(step["outputs"])
    lines = []
    ok = code == 0
    if code != 0:
        tail = next((ln for ln in reversed(text.splitlines()) if ln.strip()), "no output")
        lines.append(f"FAIL {step['name']}: exit {code if code is not None else '-'}: {tail[:200]}")
    unmade = [o for o in step["outputs"] if o not in after]
    if unmade:
        ok = False
        lines.append(f"FAIL {step['name']}: declared output not produced: {', '.join(unmade)}")
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k) and k not in outputs)
    if changed:
        ok = False
        lines.append(f"FAIL {step['name']}: changed outside its declared outputs: {', '.join(changed[:10])}"
                     + (f" (+{len(changed) - 10})" if len(changed) > 10 else ""))
    if ok:
        fresh = [o for o in step["outputs"] if before.get(o) != after.get(o)]
        lines.append(f"PASS {step['name']}: {len(step['outputs'])} declared output(s) present, {len(fresh)} written by this run")
    return ok, lines
