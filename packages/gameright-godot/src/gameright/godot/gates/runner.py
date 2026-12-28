from __future__ import annotations
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from gameright.core import enginefact
from gameright.core.deps import find_program
from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk, parse_routes


DEFAULT_GATE_TIMEOUT = 180


DEFAULT_SMOKE_TIMEOUT = 120


COMPILE_RE = re.compile(r"Parse Error|Compile Error|Failed to compile|Failed to load script")


HARD_RE = re.compile(r"SCRIPT ERROR:|Parse Error|Compile Error|ERROR: Failed|Lambda capture at index")


def godot_bin(explicit: str | None = None) -> Path | None:
    """Find a Godot binary: --godot, $GODOT_BIN, PATH, the pinned install.

    The resolution itself is gameright-core's one finder
    (``gameright.core.deps.find_program``, driven by the deps declaration's
    [godot] entry) since the step-5 consolidation retired this
    module's own copy — the gates, ship's export, and shot's capture
    had each grown one, and they had diverged. This wrapper keeps
    the gates' long-standing name and signature over it.
    """
    return find_program("godot", explicit)


def _no_godot(what: str) -> Found:
    return Found(
        lines=[
            "No Godot binary found (--godot, $GODOT_BIN, a godot on PATH, "
            "or the pinned install under ~/.local/share/godot).",
            f"Nothing was run for {what}; a machine without Godot is not "
            "a failure of the tree.",
        ],
        fields={"godot": "missing"},
    )


def _not_a_project(root: Path, what: str) -> Found:
    # project_godot=missing, not godot=missing: this refusal is
    # reached before any binary lookup (trace X, #580).
    # The tree's engine fact (issue #949): when the tree
    # declares an engine, the refusal names it — the declared
    # engine is the reason this Godot surface stands down.
    # No fact stands: the standing words, unchanged.
    engine, declared, problem = enginefact.tree_engine(root)
    if problem is not None:
        return Found(lines=[problem], fields={"project_godot": "missing"})
    lines = [
        f"No project.godot under {root}.",
        f"{what} gates a Godot project; this tree has none to run.",
    ]
    if declared and engine == enginefact.GODOT:
        lines.append(
            "The tree declares engine: godot in SETUP_NOTES.md, "
            "but no project.godot stands at its root — the "
            "declaration and the tree disagree."
        )
    elif declared:
        lines.append(
            f"The tree declares engine: {engine} in SETUP_NOTES.md; "
            f"{what} serves Godot trees, and this tree declares "
            "it serves another engine."
        )
    return Found(
        lines=lines,
        fields={"project_godot": "missing"},
    )


def _negative_timeout(timeout: int) -> Found | None:
    """The refusal for a negative --timeout, or None when it is sane.

    A negative timeout expires before Godot starts, so the gate
    would report a timeout that never happened — the same silent
    acceptance the negative prove thresholds had (round-14 audit
    F1 sweep).
    """
    if timeout >= 0:
        return None
    return Found(
        lines=[
            f"--timeout must be 0 or more, got {timeout}: a negative "
            "timeout expires before Godot starts, so the run would "
            "report a timeout that never happened. Nothing was run."
        ],
        status="FAIL",
        fields={"error": "negative-timeout", "timeout": timeout},
    )


@dataclass
class GodotRun:
    exit_code: int | None  # None on timeout
    timed_out: bool
    ms: int
    out: str
    err: str

    @property
    def status(self) -> str:
        if self.timed_out:
            return "TIMEOUT"
        return f"EXIT={self.exit_code}"

    @property
    def text(self) -> str:
        return self.out + "\n" + self.err


def _run_cmd(cmd: list[str], root: Path, timeout: int) -> GodotRun:
    """Run one command line, capturing output; a timeout kills only this run."""
    start = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        return GodotRun(
            proc.returncode, False, int((time.time() - start) * 1000),
            proc.stdout, proc.stderr,
        )
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return GodotRun(None, True, int((time.time() - start) * 1000), out, err)
    except OSError as exc:
        return GodotRun(None, False, int((time.time() - start) * 1000), "", str(exc))


def _run_godot(
    exe: Path, root: Path, argv: list[str], timeout: int
) -> GodotRun:
    """Run Godot once, capturing output; a timeout kills only this run."""
    return _run_cmd([str(exe), *argv], root, timeout)


def _error_lines(text: str, limit: int = 8) -> list[str]:
    """Error/warning lines with their `at:` continuation, demo-style."""
    out: list[str] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(("SCRIPT ERROR", "ERROR", "WARNING", "Unicode parsing error")):
            entry = line.strip()
            if i + 1 < len(lines) and lines[i + 1].strip().startswith("at:"):
                entry += " " + lines[i + 1].strip()
            if entry not in out:
                out.append(entry[:200])
        if len(out) >= limit:
            break
    return out


def _resolved(root: Path) -> Path:
    """The root as an absolute path. The gates run Godot with
    cwd=root AND --path str(root) built from the same root, so a
    relative root is applied twice (proj1/proj1): Godot exits 1 on a
    healthy project and every gate fails it. found._root resolves
    for CLI callers; resolving at each gate entry keeps the gates
    correct for programmatic callers too."""
    return root.resolve()
