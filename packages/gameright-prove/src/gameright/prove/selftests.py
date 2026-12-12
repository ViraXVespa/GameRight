"""selftests — run a target repo's own selftests.

Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

from gameright.core.found import Found, _git, _missing_root, _rel, _walk


# --------------------------------------------------------------------------
# selftests — run a target repo's own selftests
# --------------------------------------------------------------------------

# A selftest that cannot run because an optional executable or module is
# missing is a SKIP, never a FAIL (demo: check_selftests classify).
_SKIP_RE = re.compile(
    r"ModuleNotFoundError: No module named '[\w.]+'"
    r"|No such file or directory: '[^']*(?:godot|grok|ffmpeg|ffprobe|tesseract"
    r"|chrome|chromium|msedge)[^']*'"
    r"|RESULT SKIP\b",
    re.I,
)

_DISCOVER_MAX_BYTES = 2_000_000

# An actual main guard, not a prose mention of one: this module's own
# source talks about ``__main__`` blocks and --selftest in its docs, and
# a substring test would discover (and run) the checker itself.
_MAIN_GUARD_RE = re.compile(r"^if __name__ == ['\"]__main__['\"]", re.M)

# A real --selftest flag, the demo's own test (check_prove SELFTEST_FLAG):
# an add_argument('--selftest'...) call or a '--selftest' in sys.argv
# test — not a prose or dispatch-table mention of the word.
_SELFTEST_FLAG_RE = re.compile(
    r"""^\s*(?:\w+\.add_argument\(\s*['"]--selftest|.*['"]--selftest['"]\s+in\s+(?:sys\.)?argv\b)""",
    re.M,
)

# Entry dispatchers (a COMMANDS/MODULE table) carry their subcommands'
# flags in prose; the flags live in the modules they dispatch to.
_DISPATCHER_RE = re.compile(r"^(?:COMMANDS|MODULE)\s*=", re.M)


def _classify(rc: int | None, text: str) -> tuple[str, str]:
    if rc is None:
        return "FAIL", "timeout"
    match = _SKIP_RE.search(text)
    if rc == 0:
        if match and match.group(0).upper().startswith("RESULT SKIP"):
            return "SKIP", match.group(0).strip()[:120]
        return "PASS", ""
    if match:
        return "SKIP", match.group(0).strip()[:120]
    lines = [line for line in text.splitlines() if line.strip()]
    # With a traceback, the detail is the exception line after it, not
    # the "Traceback" header or an earlier planted failure (demo's rule).
    tb = max(
        (i for i, line in enumerate(lines) if line.startswith("Traceback")),
        default=-1,
    )
    if tb >= 0:
        exc = [line for line in lines[tb + 1:] if not line[:1].isspace()]
        if exc:
            return "FAIL", ("Traceback: " + exc[0].strip())[:160]
    first = next(
        (line for line in lines if re.search(r"FAIL|Error|Traceback", line)),
        lines[-1] if lines else f"exit {rc}",
    )
    return "FAIL", first.strip()[:160]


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
    folder that advertises the flag and has a ``__main__`` block. Test
    files are run through unittest discovery instead — a tests/ folder
    excludes its files wherever it sits in the tree (a path component,
    not a leading prefix: packages/<pkg>/tests/ counts too)."""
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
            if (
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
        status, why, secs = _run(
            root, [sys.executable, "-m", "unittest", "discover", "-s", "tests"], timeout
        )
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
