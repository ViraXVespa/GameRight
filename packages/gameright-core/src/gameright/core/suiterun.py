"""suiterun — run one unittest suite and end its output with the failures.

CI invokes the suites through this runner instead of a bare
``python -m unittest discover`` (issue #854). A bare discover buries
its FAIL lines wherever the suite's own output leaves them: on
PR #848 two jobs failed on one test and neither job's log tail said
which test or what assertion — the failing line sat far up the
aggregated output under a corpus-state dump, and the repo's owner
read the CI without learning what had failed. This runner runs the
same discovery through unittest's own API, so the suite's output is
byte-for-byte the runner's own, and then — only when the suite
failed — prints a failure summary LAST: every failing or erroring
test's name and the exception line that ends its traceback (the
line carrying the assertion), never the whole stack dump. The same
summary is appended to ``$GITHUB_STEP_SUMMARY`` when that variable
is set, so the checks surface answers "what failed" without opening
the log at all, and to the file ``$GAMERIGHT_FAILURE_SUMMARY`` names
when a caller (the aggregated CI step) collects every suite's
summary to re-print at the very end of a multi-suite job.

Exit codes are unittest's own: 0 when the suite passes, 1 when it
does not. A passing suite emits no summary. The module lives in
gameright-core because every suite-running context already carries
core: the CI tests job installs every package, and each
package-independence venv installs its package's declared deps,
core among them for every package in the tree.
"""
from __future__ import annotations

import argparse
import os
import sys
import unittest
from pathlib import Path


def _exception_line(traceback_text: str) -> str:
    """The exception line ending a unittest traceback — the last
    non-empty line, which is where the assertion (or the error's own
    name) stands. The stack frames above it are the suite output's
    business; the summary carries only this line."""
    lines = [line for line in traceback_text.splitlines() if line.strip()]
    return lines[-1].strip() if lines else ""


def failure_entries(result: unittest.TestResult) -> list[tuple[str, str, str]]:
    """(kind, test id, exception line) for every failure and error in
    a finished result, failures first, each in run order. The test
    is named by its id (module.Class.method): unambiguous on one
    line, where str(test) repeats the method around the class."""
    entries: list[tuple[str, str, str]] = []
    for kind, rows in (("FAIL", result.failures), ("ERROR", result.errors)):
        for test, traceback_text in rows:
            entries.append((kind, test.id(), _exception_line(traceback_text)))
    return entries


def plain_summary(
    label: str, entries: list[tuple[str, str, str]], tests_run: int
) -> str:
    """The summary as it stands at the end of a job's output."""
    lines = [f"---- failure summary: {label} ----"]
    for kind, test, exception in entries:
        lines.append(f"{kind}: {test} — {exception}" if exception else f"{kind}: {test}")
    lines.append(
        f"{len(entries)} of {tests_run} tests failed or errored; "
        "this summary stands last in the suite's output."
    )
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


def run_suite(
    start_dir: str,
    *,
    pattern: str = "test*.py",
    top_level_dir: str | None = None,
    label: str | None = None,
    stream=None,
    environ: dict[str, str] | None = None,
) -> int:
    """Discover and run one suite; on failure, emit the summary last.

    Returns unittest's own verdict as an exit code: 0 pass, 1 fail.
    """
    if stream is None:
        stream = sys.stderr
    if environ is None:
        environ = os.environ
    label = label if label is not None else start_dir
    suite = unittest.TestLoader().discover(
        start_dir, pattern=pattern, top_level_dir=top_level_dir
    )
    result = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    if result.wasSuccessful():
        return 0
    entries = failure_entries(result)
    text = plain_summary(label, entries, result.testsRun)
    # The suite's own prints ride stdout, buffered when it is a pipe
    # or a file, while unittest and this summary ride the runner's
    # stream: flush stdout first, or a suite that prints after its
    # failure lands its dump AFTER the summary in the merged job
    # output — the burial this runner exists to end.
    try:
        sys.stdout.flush()
    except (OSError, ValueError):
        pass
    print(text, file=stream)
    stream.flush()
    collected = environ.get("GAMERIGHT_FAILURE_SUMMARY")
    if collected:
        _append(collected, text + "\n")
    step_summary = environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        _append(step_summary, markdown_summary(label, entries))
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gameright.core.suiterun",
        description=(
            "Run one unittest suite (discover semantics, like "
            "python -m unittest discover) and, when it fails, end the "
            "output with a failure summary naming each failing test "
            "and its assertion (issue #854)."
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
    args = parser.parse_args(argv)
    if not Path(args.start_dir).is_dir():
        print(
            f"suiterun: {args.start_dir} is not a directory; no suite ran.",
            file=sys.stderr,
        )
        return 1
    return run_suite(
        args.start_dir,
        pattern=args.pattern,
        top_level_dir=args.top_level_dir,
        label=args.label,
    )


if __name__ == "__main__":
    raise SystemExit(main())
