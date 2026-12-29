"""suiterun — run one unittest suite and end its output with the failures.

CI invokes the suites through this runner instead of a bare
``python -m unittest discover`` (issue #854). A bare discover buries
its FAIL lines wherever the suite's own output leaves them: on
PR #848 two jobs failed on one test and neither job's log tail said
which test or what assertion — the failing line sat far up the
aggregated output under a corpus-state dump, and the repo's owner
read the CI without learning what had failed. This runner runs the
same discover in a fresh child interpreter — the exact invocation it
replaces — streams the child's output through as it comes, and
then, only when the suite failed, prints a failure summary LAST:
every failing or erroring test's name and the exception line that
ends its block in unittest's own output (the line carrying the
assertion), never the whole stack dump. The same summary is
appended to ``$GITHUB_STEP_SUMMARY`` when that variable is set, so
the checks surface answers "what failed" without opening the log at
all, and to the file ``$GAMERIGHT_FAILURE_SUMMARY`` names when a
caller (the aggregated CI step) collects every suite's summary to
re-print at the very end of a multi-suite job.

The details form (``$GAMERIGHT_FAILURE_DETAILS``, issue #2107):
when a caller names a details directory, the full FAIL/ERROR
blocks are the report's evidence, not its body — each suite's
blocks are written, in their original form and order, to a
label-keyed file in that directory, and held back from the
stream, so the aggregated job's log carries the suites' output
without the traceback mass and ends with the one collected
summary, each failing test named once. The summary's closing
line names the detail file, so any failure's full traceback is
reachable from the report without re-running. With a collector
named beside the details directory the summary goes to the
collector only — its one printing is the aggregator's. Callers
that name no details directory (a standalone run, prove's
affected run) get the standing form byte for byte.

The modules form (``--modules-from``, issue #2090) runs a named
subset of a suite's modules in the same fresh child, the suite
directory on the child's path, with the same failure summary.

The child process is the design, not an implementation detail: an
in-process runner is imported as ``gameright.core.*`` before
discovery starts, and that pre-import poisons the suite it runs —
the suites' test files put the checkout's ``src/`` on ``sys.path``
to test the checkout's code, but an already-imported parent package
wins, so the suite silently tests the installed copy instead (this
module's first form failed PR #855's CI on exactly that: one
control test in both red jobs). A fresh ``python -m unittest
discover`` child carries no import state of the runner's, so the
suite runs under the same semantics as the bare invocation.

Exit codes are the child's own: 0 when the suite passes, discover's
code when it does not (a child killed by a signal reports as 1 — the
summary names that case). A passing suite emits no summary. The
module lives in gameright-core because every suite-running context
already carries core: the CI tests job installs every package, and
each package-independence venv installs its package's declared
deps, core among them for every package in the tree.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

_HEADER_RE = re.compile(r"^(FAIL|ERROR): (.+)$")
_SEPARATOR_RE = re.compile(r"^={10,}$")
_RAN_RE = re.compile(r"^Ran \d+ tests?")


def _exception_line(block_lines: list[str]) -> str:
    """The exception line ending a FAIL/ERROR block — its last
    non-empty, non-separator line (a block's tail carries the
    ``------`` line that stands before the ``Ran N tests`` footer),
    which is where the assertion (or the error's own name) stands.
    The stack frames above it are the suite output's business; the
    summary carries only this line."""
    lines = [
        line
        for line in block_lines
        if line.strip() and not re.fullmatch(r"[-=]+", line.strip())
    ]
    return lines[-1].strip() if lines else ""


def parse_failure_blocks(text: str) -> list[tuple[str, str, str]]:
    """(kind, test, exception line) for every FAIL/ERROR block in
    unittest's text output, in output order.

    A block opens with a line of ``=`` separators followed by the
    ``FAIL: <test>`` / ``ERROR: <test>`` header unittest prints —
    requiring the separator keeps a suite's own printed lookalike
    lines from being read as blocks. A block runs until the next
    separator line or the ``Ran N tests`` footer.
    """
    entries: list[tuple[str, str, str]] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        header = _HEADER_RE.match(lines[i])
        if header and i > 0 and _SEPARATOR_RE.match(lines[i - 1]):
            block: list[str] = []
            j = i + 1
            while (
                j < len(lines)
                and not _SEPARATOR_RE.match(lines[j])
                and not _RAN_RE.match(lines[j])
            ):
                block.append(lines[j])
                j += 1
            entries.append(
                (header.group(1), header.group(2).strip(), _exception_line(block))
            )
            i = j
        else:
            i += 1
    return entries


def plain_summary(
    label: str, entries: list[tuple[str, str, str]], detail: str
) -> str:
    """The summary as it stands at the end of a job's output."""
    lines = [f"---- failure summary: {label} ----"]
    for kind, test, exception in entries:
        lines.append(f"{kind}: {test} — {exception}" if exception else f"{kind}: {test}")
    lines.append(detail)
    return "\n".join(lines)


def markdown_summary(label: str, entries: list[tuple[str, str, str]]) -> str:
    """The summary as it stands in the GitHub step summary: brief,
    one bullet per failing test."""
    lines = [f"### Failing tests — {label}", ""]
    for kind, test, exception in entries:
        lines.append(
            f"- {kind}: `{test}` — {exception}" if exception else f"- {kind}: `{test}`"
        )
    return "\n".join(lines) + "\n"


def _append(path: str, text: str) -> None:
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(text)


def detail_filename(label: str) -> str:
    """The detail file's name for a suite label: the label with
    every run of non-name characters folded to one dash, so a
    sharded label (``suite [shard 2/4]``) keys its own file and
    no two writers in one details directory share a name."""
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", label).strip("-.") or "suite"
    return f"{name}.txt"


def _emit_summary(
    label: str,
    entries: list[tuple[str, str, str]],
    detail: str,
    stream,
    environ: dict[str, str],
    *,
    to_stream: bool = True,
) -> None:
    text = plain_summary(label, entries, detail)
    if to_stream:
        print(text, file=stream)
        stream.flush()
    collected = environ.get("GAMERIGHT_FAILURE_SUMMARY")
    if collected:
        _append(collected, text + "\n")
    step_summary = environ.get("GITHUB_STEP_SUMMARY")
    if step_summary and entries:
        _append(step_summary, markdown_summary(label, entries))


def run_suite(
    start_dir: str,
    *,
    pattern: str = "test*.py",
    top_level_dir: str | None = None,
    label: str | None = None,
    stream=None,
    environ: dict[str, str] | None = None,
    modules: list[str] | None = None,
    module_times: bool = False,
) -> int:
    """Run one suite in a fresh discover child; on failure, emit
    the summary last. Returns the child's exit code (0 pass; a
    signal death reports as 1). With ``modules``, the child runs
    those modules instead, its directory on the path. With
    ``module_times`` the modules child is the timing form
    (``suiteshardchild.py``, beside this module, run by
    path — never imported, so the suite's own path
    insertions bind the packages as they do under the
    plain form), which prints each module's seconds after
    the run — the record the board re-earn's seconds form
    prices from (issue #2539); the run's grammar and exit
    form are unittest's own either way."""
    if stream is None:
        stream = sys.stderr
    if environ is None:
        environ = os.environ
    label = label if label is not None else start_dir
    child_env = None
    if modules is None and top_level_dir is None:
        from .platformtests import held_in_suite

        held = held_in_suite(start_dir)
        if held:
            modules = sorted(p.stem for p in Path(start_dir).glob(pattern)
                             if p.stem not in held)
            if not modules:
                stream.write(f"{label}: every module is held by the platform sweep.\n")
                return 0
    if modules is not None:
        if module_times:
            # The timing child runs by path, never by module
            # name: importing the gameright package to reach
            # it would bind that package from the install
            # before the suite's own path insertions can
            # bind it from the tree, and suites carry
            # controls that read the binding (the checkout
            # root one of them finds). The child is
            # stdlib-only, so the interpreter reaches the
            # suite exactly as python -m unittest does.
            argv = [sys.executable,
                    str(Path(__file__).with_name(
                        "suiteshardchild.py")), *modules]
        else:
            argv = [sys.executable, "-m", "unittest", *modules]
        child_env = dict(environ)
        prior = child_env.get("PYTHONPATH", "")
        child_env["PYTHONPATH"] = start_dir + (os.pathsep + prior if prior else "")
    else:
        argv = [sys.executable, "-m", "unittest", "discover",
                "-s", start_dir, "-p", pattern]
        if top_level_dir is not None:
            argv += ["-t", top_level_dir]
    proc = subprocess.Popen(
        argv,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        errors="replace",
        env=child_env,
    )
    details_dir = environ.get("GAMERIGHT_FAILURE_DETAILS")
    captured: list[str] = []
    detail_lines: list[str] = []
    assert proc.stdout is not None
    if not details_dir:
        for line in proc.stdout:
            stream.write(line)
            captured.append(line)
    else:
        # The details form: stream the child's output as it
        # comes, holding back the FAIL/ERROR blocks (the same
        # grammar parse_failure_blocks reads: a block opens at a
        # separator line followed by a FAIL/ERROR header and runs
        # to the next separator or the Ran footer). A separator
        # line is held one line back until the next line decides
        # whether it opens a block.
        in_block = False
        pending_sep: str | None = None
        for line in proc.stdout:
            captured.append(line)
            if in_block:
                if _SEPARATOR_RE.match(line) or _RAN_RE.match(line):
                    in_block = False
                else:
                    detail_lines.append(line)
                    continue
            if pending_sep is not None and not in_block:
                if _HEADER_RE.match(line):
                    detail_lines.append(pending_sep)
                    detail_lines.append(line)
                    pending_sep = None
                    in_block = True
                    continue
                stream.write(pending_sep)
                pending_sep = None
            if not in_block:
                if _SEPARATOR_RE.match(line):
                    pending_sep = line
                else:
                    stream.write(line)
        if pending_sep is not None:
            stream.write(pending_sep)
    stream.flush()
    rc = proc.wait()
    if rc == 0:
        return 0
    entries = parse_failure_blocks("".join(captured))
    if entries:
        if details_dir:
            filename = detail_filename(label)
            target = Path(details_dir) / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("".join(detail_lines), encoding="utf-8")
            detail = (
                f"{len(entries)} test(s) failed or errored; "
                f"full tracebacks stand in {filename} "
                "(the failure-details file for this suite)."
            )
        else:
            detail = (
                f"{len(entries)} test(s) failed or errored; "
                "this summary stands last in the suite's output."
            )
    else:
        detail = (
            f"the suite exited {rc} with no FAIL/ERROR blocks in its "
            "output to name — the failure stands in the output above, "
            "not in any test's assertion."
        )
    _emit_summary(
        label,
        entries,
        detail,
        stream,
        environ,
        to_stream=not (details_dir and environ.get("GAMERIGHT_FAILURE_SUMMARY")),
    )
    return rc if rc > 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gameright.core.suiterun",
        description=(
            "Run one unittest suite (a fresh python -m unittest "
            "discover child) and, when it fails, end the output with "
            "a failure summary naming each failing test and its "
            "assertion (issue #854)."
        ),
    )
    parser.add_argument(
        "-s",
        "--start-dir",
        required=True,
        help="the tests directory to discover, as discover's -s",
    )
    parser.add_argument(
        "-p",
        "--pattern",
        default="test*.py",
        help="the discovery pattern, as discover's -p (default test*.py)",
    )
    parser.add_argument(
        "-t",
        "--top-level-dir",
        default=None,
        help="the top-level directory, as discover's -t (default: the start dir)",
    )
    parser.add_argument(
        "--label",
        default=None,
        help="the suite's name in the failure summary (default: the start dir)",
    )
    parser.add_argument(
        "--modules-from",
        default=None,
        help="a file naming one module of the suite per line; "
        "run those, not discovery",
    )
    parser.add_argument(
        "--module-times",
        action="store_true",
        help="with --modules-from, run the modules through "
        "the timing child, which prints each module's "
        "seconds after the run (issue #2539)",
    )
    args = parser.parse_args(argv)
    if not Path(args.start_dir).is_dir():
        print(
            f"suiterun: {args.start_dir} is not a directory; no suite ran.",
            file=sys.stderr,
        )
        return 1
    modules = None
    if args.modules_from is not None:
        modules = Path(args.modules_from).read_text().split()
    return run_suite(
        args.start_dir,
        pattern=args.pattern,
        top_level_dir=args.top_level_dir,
        label=args.label,
        modules=modules,
        module_times=args.module_times,
    )


if __name__ == "__main__":
    raise SystemExit(main())
