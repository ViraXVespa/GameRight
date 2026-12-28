"""Run one platform case on this machine."""
from __future__ import annotations

import codecs
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core import platformfact
from gameright.core.suiterun import parse_failure_blocks
from ..caseexec.case import _judge
from .declare import PlatformCase


@dataclass
class Outcome:
    id: str
    verdict: str
    detail: str
    seconds: float = 0.0
    known: list[str] = field(default_factory=list)
    output: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)


def _child_env(extra_path: Path | None = None, godot: str = "") -> dict[str, str]:
    env = dict(os.environ)
    if godot:
        env["GODOT_BIN"] = godot
    if extra_path is not None:
        prior = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(extra_path) + (os.pathsep + prior if prior else "")
    return env


def _encoding(env: dict[str, str]) -> str | None:
    """The encoding a Python child writes in, when the environment names one."""
    name = env.get("PYTHONIOENCODING", "").split(":")[0]
    try:
        return codecs.lookup(name).name if name else None
    except LookupError:
        return None


def _call(argv: list[str], root: Path, timeout: int, env: dict[str, str]) -> tuple[int | None, str, str]:
    try:
        proc = subprocess.run(
            argv, cwd=root, env=env, capture_output=True, text=True,
            encoding=_encoding(env), errors="replace", timeout=timeout,
            stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "", f"timed out after {timeout}s"
    except OSError as exc:
        return None, "", f"could not start {argv[0]} ({exc})"
    return proc.returncode, (proc.stdout or "") + (proc.stderr or ""), ""


def _resolve(token: str, python: str) -> tuple[str, str]:
    if token == "{python}":
        return python, ""
    if token == "{gameright}":
        found = platformfact.sibling_program("gameright")
        return (str(found), "") if found.is_file() else ("", f"no gameright beside {sys.executable}")
    if token == "{godot}":
        from gameright.core.deps import find_program

        found = find_program("godot")
        return (str(found), "") if found else ("", "no Godot binary found (set GODOT_BIN)")
    return os.path.expanduser(token), ""


def _suite_groups(root: Path, tests: tuple[str, ...]) -> list[tuple[Path, list[str]]]:
    """Modules grouped by the directory they import from: a package's
    modules run under their dotted names, a plain folder's as
    top-level modules."""
    groups: dict[Path, list[str]] = {}
    for entry in tests:
        rel, _, part = entry.partition("::")
        path = root / rel
        parts = [path.stem] + ([part] if part else [])
        base = path.parent
        while (base / "__init__.py").is_file() and base != root:
            parts.insert(0, base.name)
            base = base.parent
        groups.setdefault(base, []).append(".".join(parts))
    return list(groups.items())


def _godot_for(case: PlatformCase, python: str) -> str:
    """The Godot a case that needs it hands its children."""
    return _resolve("{godot}", python)[0] if "godot" in case.needs else ""


def _run_tests(root: Path, case: PlatformCase, python: str, timeout: int) -> tuple[str, str, str]:
    outputs, failed = [], []
    godot = _godot_for(case, python)
    for base, names in _suite_groups(root, case.tests):
        rc, out, problem = _call([python, "-m", "unittest", *names], root, timeout,
                                 _child_env(base, godot))
        if problem:
            return "UNRUNNABLE", problem, out
        outputs.append(out)
        if rc != 0:
            failed.append(f"exit {rc}")
    text = "\n".join(outputs)
    if failed:
        return "FAIL", ", ".join(failed), text
    verdict, detail = _judge(case.case, 0, text, None)
    ran = sum(int(n) for n in re.findall(r"^Ran (\d+) tests?", text, re.M))
    skipped = sum(int(n) for n in re.findall(r"skipped=(\d+)", text))
    if verdict == "PASS":
        detail = f"{ran} tests" + (f", {skipped} skipped" if skipped else "")
    return verdict, detail, text


def _run_command(root: Path, case: PlatformCase, python: str, timeout: int) -> tuple[str, str, str]:
    argv = []
    for token in platformfact.split_command(case.case.run):
        value, problem = _resolve(token, python)
        if problem:
            return "UNRUNNABLE", problem, ""
        argv.append(value)
    rc, out, problem = _call(argv, root, timeout, _child_env(godot=_godot_for(case, python)))
    if problem:
        return "UNRUNNABLE", problem, out
    verdict, detail = _judge(case.case, rc, out, None)
    return verdict, detail, out


def execute(root: Path, case: PlatformCase, python: str, timeout: int) -> Outcome:
    started = time.monotonic()
    for program in case.needs:
        missing = _resolve("{godot}", python)[1] if program == "godot" else (
            "" if shutil.which(program) else f"{program} is not on PATH")
        if missing:
            return Outcome(case.id, "UNRUNNABLE", f"needs {program}: {missing}")
    runner = _run_tests if case.tests else _run_command
    verdict, detail, out = runner(root, case, python, case.timeout or timeout)
    failures = [f"{kind}: {test}: {line}" for kind, test, line in parse_failure_blocks(out)] \
        if case.tests and verdict == "FAIL" else []
    if failures:
        detail += f", {len(failures)} failing"
    return Outcome(case.id, verdict, detail, round(time.monotonic() - started, 1),
                   output=out.splitlines()[-60:], failures=failures)
