from __future__ import annotations
import subprocess
from pathlib import Path
from gameright.core.deps import find_program
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    stray_ok,
)
from .files import _emit, _gd_files


def _gdtool_missing(what: str, program: str) -> Found:
    return Found(
        lines=[
            f"{what} needs {program}, a declared external program "
            "of the godot toolset (from gdtoolkit), which is not "
            "installed on this machine — declared, not installed, "
            "so nothing was checked.",
            "Install it with: python3 -m pip install gdtoolkit, "
            "keeping its scripts on PATH; `gameright prove deps` "
            "reports the declaration against this machine.",
        ],
        fields={program: "missing"},
    )


def _gdtool_refusal(
    what: str, *, limit: int, timeout: int
) -> Found | None:
    """The two checks' shared argument refusals, in the siblings'
    plain words: a negative limit slices invented rows into the
    report, and a negative timeout expires before the program
    starts, so either would report a verdict the values never
    named. Nothing is run."""
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "limit slices from the end and invents elided rows "
                "that do not exist. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if timeout < 0:
        return Found(
            lines=[
                f"--timeout must be 0 or more, got {timeout}: a "
                "negative timeout expires before the program "
                "starts, so the run would report a timeout that "
                "never happened. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-timeout", "timeout": timeout},
        )
    return None


def _run_gdtool(
    exe: Path, argv: list[str], root: Path, timeout: int
) -> tuple[int | None, str, str, bool]:
    """Run one gdtoolkit program over the tree, capturing output.

    Returns (exit code, stdout, stderr, timed out); the exit code
    is None on a timeout or an OS-level launch failure, whose text
    rides in stderr. The gates' runner discipline: the run is
    bounded, stdin is closed, a timeout kills only this run."""
    try:
        proc = subprocess.run(
            [str(exe), *argv],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        return proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
        err = exc.stderr
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        return None, "", err or "", True
    except OSError as exc:
        return None, "", str(exc), False


def _gdtool_gate(
    root: Path, program: str, what: str, root_what: str
) -> tuple[Found | None, Path | None, list[str]]:
    """The two checks' shared spine: the root stands, the tree's
    scripts are gathered, the declared program is resolved.

    Returns (early, exe, rels): a non-None ``early`` is the result
    to return as-is (the root missing, no scripts to judge, or the
    program declared-but-not-installed); otherwise ``exe`` is the
    program to run over the root-relative paths ``rels``."""
    if not root.is_dir():
        return _missing_root(root, root_what), None, []
    files = _gd_files(root)
    if not files:
        return (
            Found(
                lines=[
                    f"no GDScript files under {root} — nothing for "
                    f"{what} to read."
                ],
                status="PASS",
                fields={"files": 0},
            ),
            None,
            [],
        )
    exe = find_program(program)
    if exe is None:
        return _gdtool_missing(what, program), None, []
    return None, exe, [_rel(root, p) for p in files]


def _gdtool_timeout(
    what: str, program: str, timeout: int, files: int
) -> Found:
    return Found(
        lines=[
            f"{what}: {program} did not finish within {timeout} "
            "seconds, so nothing was judged. Raise --timeout if "
            "the tree is large."
        ],
        status="FAIL",
        fields={"error": "timeout", "timeout": timeout, "files": files},
    )


def _gdtool_unattributed(
    what: str, program: str, err: str, files: int
) -> Found:
    """The program failed without naming a file: the failure is
    reported with the program's own words, never passed over."""
    lines = [
        f"{what}: {program} did not run to a verdict and named no "
        "file; its own output follows. Nothing was judged."
    ]
    lines += [_clip(l) for l in err.splitlines() if l.strip()][:8]
    return Found(
        lines=lines,
        status="FAIL",
        fields={"error": "tool-failed", "files": files},
    )


def _unreadable(err_lines: list[str], rels: list[str]) -> dict[str, str]:
    """Parse-error blocks in a gdtoolkit program's stderr.

    Both programs print an unparseable file as a block headed by
    the file's path alone on a line (``<path>:``), the offending
    source and its caret under it, then the parser's complaint.
    Returns {rel: complaint} for the files so named, the complaint
    being the block's first ``Unexpected ...`` line where one
    stands, else a plain statement that the file did not parse."""
    out: dict[str, str] = {}
    wanted = set(rels)
    for i, line in enumerate(err_lines):
        head = line.strip()
        if head.endswith(":") and head[:-1] in wanted:
            rel = head[:-1]
            complaint = "the program could not parse this file"
            for follow in err_lines[i + 1 : i + 14]:
                text = follow.strip()
                if text.startswith(("Unexpected", "ERROR")):
                    complaint = text
                    break
            out[rel] = complaint
    return out


def _elide(rows: list[str], limit: int) -> list[str]:
    """Cap the printed rows at ``limit``; the counts in the result
    fields always cover all (the unused check's elision form)."""
    if len(rows) <= limit:
        return rows
    return rows[:limit] + [
        f"... {len(rows) - limit} more rows (raise --limit to see "
        "them; the counts cover all)"
    ]


def format_check(
    root: Path, *, limit: int = 24, timeout: int = 120
) -> Found:
    """Format check over a tree, via gdformat's --check reading.

    Read-only: gdformat is asked what it *would* reformat and the
    findings are the result; no file is ever written. A file the
    program cannot parse files as UNREADABLE with the parser's
    complaint — a tree's formatting state includes the files its
    formatter cannot read."""
    refusal = _gdtool_refusal("prove format", limit=limit, timeout=timeout)
    if refusal is not None:
        return refusal
    early, exe, rels = _gdtool_gate(
        root, "gdformat", "prove format", "a tree to check the formatting of"
    )
    if early is not None:
        return early
    code, _out, err, timed_out = _run_gdtool(
        exe, ["--check", *rels], root, timeout
    )
    if timed_out:
        return _gdtool_timeout("prove format", "gdformat", timeout, len(rels))
    err_lines = err.splitlines()
    reformat = [
        line[len("would reformat ") :]
        for line in err_lines
        if line.startswith("would reformat ")
    ]
    unreadable = _unreadable(err_lines, rels)
    rows = [f"FORMAT\t{rel}" for rel in reformat]
    rows += [
        f"UNREADABLE\t{rel}\t{_clip(complaint)}"
        for rel, complaint in sorted(unreadable.items())
    ]
    if code is None or (code != 0 and not rows):
        return _gdtool_unattributed(
            "prove format", "gdformat", err, len(rels)
        )
    return Found(
        lines=_elide(rows, limit),
        status="FAIL" if rows else "PASS",
        fields={
            "files": len(rels),
            "reformat": len(reformat),
            "unreadable": len(unreadable),
        },
    )


def format_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        format_check(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", 24) or 24),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
        ),
    )
