"""selftests — run a target repo's own selftests.

Split out of ``prove.py`` (issue #307); issue #308 made
discovery declarative and ``_classify`` declaration-reading.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

from gameright.core.found import Found, _git, _missing_root, _rel, _walk
from gameright.core.platformtests import held_in_suite


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ()}


# --------------------------------------------------------------------------
# selftests — run a target repo's own selftests
# --------------------------------------------------------------------------

# A selftest declares its verdict with a RESULT line — `RESULT PASS`,
# `RESULT FAIL ...`, `RESULT SKIP ...` (the house convention:
# tools/showcase.py and the demo's selftests print the same shape).
# _classify reads declarations, not output shapes (issue #308): a
# declared verdict rules at any exit code; output with no readable
# declaration fails in plain words as unclassifiable instead of
# being guessed at. The one verdict read from a crash is the
# interpreter's own: a suite dying at import on a missing module
# could not start — a SKIP, read from the traceback's exception
# line, not substring-matched over the output. Whether a missing
# *executable* is optional only the suite knows, so a suite that
# may skip for one declares RESULT SKIP itself.
_RESULT_RE = re.compile(r"^RESULT (PASS|FAIL|SKIP)\b")

_DISCOVER_MAX_BYTES = 2_000_000

# A script declares itself a selftest with this exact comment line;
# discovery reads the declaration directly (issue #308) — no flag,
# guard, or dispatcher shape is inferred for a declared script.
# Undeclared scripts are still discovered by the inference patterns
# below: the fallback for trees that have not adopted the
# declaration, kept so their selftests keep running instead of
# silently vanishing.
_DECLARE_RE = re.compile(r"^\s*# gameright: selftest\s*$", re.M)

# An actual main guard, not a prose mention of one — a substring
# test would discover (and run) the checker itself.
_MAIN_GUARD_RE = re.compile(r"^if __name__ == ['\"]__main__['\"]", re.M)

# A real --selftest flag (the demo's check_prove SELFTEST_FLAG): an
# add_argument('--selftest'...) call or a sys.argv test.
_SELFTEST_FLAG_RE = re.compile(
    r"""^\s*(?:\w+\.add_argument\(\s*['"]--selftest|.*['"]--selftest['"]\s+in\s+(?:sys\.)?argv\b)""",
    re.M,
)

# Entry dispatchers (a COMMANDS/MODULE table) carry their subcommands'
# flags in prose; the flags live in the modules they dispatch to.
_DISPATCHER_RE = re.compile(r"^(?:COMMANDS|MODULE)\s*=", re.M)


def _declared(text: str) -> tuple[str, str]:
    """The output's declared verdict: (verdict, line) from the LAST
    RESULT line — "?" when it names no known verdict, ("", "")
    when the output declares nothing."""
    verdict, line = "", ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("RESULT "):
            match = _RESULT_RE.match(stripped)
            verdict = match.group(1) if match else "?"
            line = stripped
    return verdict, line


def _traceback_exception(lines: list[str]) -> str:
    """The exception line of the output's last traceback, or "" —
    the crash's own declaration, not the "Traceback" header or an
    earlier planted failure (demo's rule)."""
    tb = max(
        (i for i, line in enumerate(lines) if line.startswith("Traceback")),
        default=-1,
    )
    if tb < 0:
        return ""
    exc = [line for line in lines[tb + 1:] if not line[:1].isspace()]
    return exc[0].strip() if exc else ""


def _classify(rc: int | None, text: str) -> tuple[str, str]:
    if rc is None:
        return "FAIL", "timeout"
    verdict, line = _declared(text)
    if verdict == "?":
        return "FAIL", (
            f"cannot classify its output: {line!r} names no verdict "
            "the classifier knows — the verdicts are RESULT PASS, "
            "RESULT FAIL and RESULT SKIP"
        )[:160]
    if verdict == "PASS":
        if rc != 0:
            return "FAIL", (
                "cannot classify its output: declared RESULT PASS "
                f"but exited {rc} — verdict and exit code disagree"
            )[:160]
        return "PASS", ""
    if verdict == "FAIL":
        return "FAIL", line[:160]
    if verdict == "SKIP":
        return "SKIP", line[:120]
    if rc == 0:
        # No declaration: a clean exit is the process's own pass.
        return "PASS", ""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    exc = _traceback_exception(lines)
    if exc.startswith("ModuleNotFoundError: No module named"):
        return "SKIP", exc[:120]
    if exc:
        return "FAIL", ("Traceback: " + exc)[:160]
    return "FAIL", (
        f"cannot classify its output: exited {rc} with no RESULT "
        "verdict and no traceback — a selftest declares its verdict "
        "with a RESULT PASS, FAIL or SKIP line"
    )[:160]


def _run(root: Path, argv: list[str], timeout: int) -> tuple[str, str, float]:
    start = time.time()
    try:
        proc = subprocess.run(
            argv,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        status, why = _classify(proc.returncode, proc.stdout + "\n" + proc.stderr)
    except subprocess.TimeoutExpired:
        status, why = _classify(None, "")
    except OSError as exc:
        status, why = "SKIP", f"could not run: {exc}"[:120]
    return status, why, time.time() - start


def discover_selftests(root: Path) -> list[tuple[str, list[str]]]:
    """Standalone ``--selftest`` scripts: any .py outside a tests/
    folder that declares itself with a ``# gameright: selftest``
    comment line, or — the fallback for undeclared trees — that
    advertises the flag and has a ``__main__`` block. Test files
    run through unittest discovery instead — a tests/ component
    anywhere in the path excludes a file."""
    items: list[tuple[str, list[str]]] = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = dirpath / name
            rel = _rel(root, path)
            if "tests" in Path(rel).parts:
                continue
            try:
                if path.stat().st_size > _DISCOVER_MAX_BYTES:
                    continue
                src = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if _DECLARE_RE.search(src) or (
                _SELFTEST_FLAG_RE.search(src)
                and _MAIN_GUARD_RE.search(src)
                and not _DISPATCHER_RE.search(src)
            ):
                items.append((rel, [sys.executable, rel, "--selftest"]))
    return sorted(items)


def _git_status(root: Path) -> str | None:
    code, out, _err = _git(root, "status", "--porcelain", "--untracked-files=all")
    return out if code == 0 else None


def _negative_timeout(timeout: int) -> Found | None:
    """The refusal for a negative --timeout, or None when it is sane.

    A negative timeout expires before anything runs, so every check
    would report a timeout that never happened — the same silent
    acceptance the negative thresholds had (round-14 audit F1 sweep).
    """
    if timeout >= 0:
        return None
    return Found(
        lines=[
            f"--timeout must be 0 or more, got {timeout}: a negative "
            "timeout expires before anything runs, so every check "
            "would report a timeout that never happened. "
            "Nothing was run."
        ],
        status="FAIL",
        fields={"error": "negative-timeout", "timeout": timeout},
    )


def selftests_run(root: Path, *, timeout: int = 120) -> Found:
    """Run the target's unittest suite and its --selftest scripts."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if not root.is_dir():
        return _missing_root(root, "selftests")
    before = _git_status(root)

    rows: list[tuple[str, str, str, float]] = []
    tests_dir = root / "tests"
    if tests_dir.is_dir() and any(tests_dir.glob("test_*.py")):
        argv = [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
        if held_in_suite(tests_dir):
            argv = [sys.executable, "-m", "gameright.core.suiterun", "-s", "tests"]
        status, why, secs = _run(root, argv, timeout)
        rows.append((status, "tests/ (unittest discover)", why, secs))
    for rel, argv in discover_selftests(root):
        status, why, secs = _run(root, argv, timeout)
        rows.append((status, rel, why, secs))

    if not rows:
        return Found(
            lines=[
                f"No selftests found under {root}: no tests/test_*.py and "
                "no --selftest scripts.",
                "Nothing was run; a tree without selftests is not a failure.",
            ],
            fields={"run": 0},
        )

    tree_changed = before is not None and _git_status(root) != before
    lines = [
        f"{status:4} {secs:5.1f}s {label}" + (f" :: {why}" if why else "")
        for status, label, why, secs in rows
    ]
    if tree_changed:
        lines.append(
            "FAIL\tthe sweep changed the working tree "
            "(git status differs before/after)"
        )
    elif before is None:
        lines.append(
            "NOTE\tthe dirty-tree guard did not run: git status is "
            "unavailable at this root (not a git working tree), so a "
            "sweep that writes files would not be caught"
        )
    counts = {key: sum(1 for row in rows if row[0] == key) for key in ("PASS", "FAIL", "SKIP")}
    failed = counts["FAIL"] + (1 if tree_changed else 0)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            "run": len(rows),
            "passed": counts["PASS"],
            "failed": failed,
            "skipped": counts["SKIP"],
            "tree_guard": "git" if before is not None else "none",
        },
    )
