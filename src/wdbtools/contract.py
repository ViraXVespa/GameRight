"""The tool-contract kit: how every wdb command talks to its caller.

The contract, carried over from the demo's tools and kept deliberately small:

- Body output stays inside a hard budget (lines and bytes). Overflow is not
  printed; the full body goes to an overflow file and one note line names it.
- The last line of stdout is always one machine-readable result line:
  ``RESULT <PASS|FAIL|INFO> k=v ...``
- Exit codes: 0 = ok (PASS or INFO), 1 = findings (FAIL), 2 = usage error
  (argparse already exits 2 on bad arguments; handlers never return it).

This module is a standalone-package candidate: it depends on nothing in the
rest of wdbtools and knows nothing about any game.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable, TextIO

STATUSES = ("PASS", "FAIL", "INFO")

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2

# The demo's tools capped stdout at ~30 lines; summaries there still reached
# hundreds of KB, so the budget here is lines AND bytes, both hard.
DEFAULT_MAX_LINES = 30
DEFAULT_MAX_BYTES = 8192


def exit_for(status: str) -> int:
    """Map a result status to its exit code."""
    if status in ("PASS", "INFO"):
        return EXIT_OK
    if status == "FAIL":
        return EXIT_FINDINGS
    raise ValueError(f"unknown status {status!r}; expected one of {STATUSES}")


def _field_value(value: object) -> str:
    text = str(value)
    if not text:
        return '""'
    if any(ch.isspace() for ch in text) or '"' in text:
        return '"' + text.replace('"', "'") + '"'
    return text


def format_result(status: str, **fields: object) -> str:
    """Build the RESULT line. Field order is the caller's keyword order."""
    exit_for(status)  # validates the status
    parts = ["RESULT", status]
    for key, value in fields.items():
        parts.append(f"{key}={_field_value(value)}")
    return " ".join(parts)


class Reporter:
    """Collects a command's body lines and prints them inside the budget.

    Handlers call ``line()`` freely; the budget is applied once, at
    ``finish()``, so a chatty handler can never flood the caller. The RESULT
    line is printed last, always, and is not counted against the budget.
    """

    def __init__(
        self,
        stream: TextIO | None = None,
        *,
        max_lines: int = DEFAULT_MAX_LINES,
        max_bytes: int = DEFAULT_MAX_BYTES,
        overflow_path: Path | None = None,
    ) -> None:
        self._stream = stream if stream is not None else sys.stdout
        self._max_lines = max_lines
        self._max_bytes = max_bytes
        self._overflow_path = overflow_path
        self._lines: list[str] = []

    def line(self, text: str = "") -> None:
        self._lines.append(str(text))

    def extend(self, lines: list[str]) -> None:
        for text in lines:
            self.line(text)

    @property
    def buffered(self) -> list[str]:
        return list(self._lines)

    def _fit(self) -> tuple[list[str], int]:
        """Return (lines to print, number omitted) under both budgets."""
        kept: list[str] = []
        used = 0
        for text in self._lines:
            cost = len(text.encode("utf-8")) + 1  # + newline
            if len(kept) >= self._max_lines or used + cost > self._max_bytes:
                break
            kept.append(text)
            used += cost
        return kept, len(self._lines) - len(kept)

    def finish(self, status: str, **fields: object) -> int:
        """Print the budgeted body, a truncation note if needed, then RESULT.

        Returns the exit code for the status. If body lines were omitted and
        an overflow path was given, the full body is written there and the
        note names it as ``detail=<path>``.
        """
        kept, omitted = self._fit()
        for text in kept:
            print(text, file=self._stream)
        if omitted:
            note = f"... {omitted} line(s) omitted (stdout budget)"
            if self._overflow_path is not None:
                self._overflow_path.parent.mkdir(parents=True, exist_ok=True)
                body = "\n".join(self._lines) + "\n"
                self._overflow_path.write_text(body, encoding="utf-8")
                note += f" detail={self._overflow_path}"
            print(note, file=self._stream)
        print(format_result(status, **fields), file=self._stream)
        return exit_for(status)


def run(
    body: Callable[[Reporter], tuple[str, dict]],
    *,
    stream: TextIO | None = None,
    overflow_path: Path | None = None,
    max_lines: int = DEFAULT_MAX_LINES,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> int:
    """Run a handler body under the contract and return its exit code.

    ``body`` receives a Reporter and returns ``(status, result_fields)``.
    """
    reporter = Reporter(
        stream,
        max_lines=max_lines,
        max_bytes=max_bytes,
        overflow_path=overflow_path,
    )
    status, fields = body(reporter)
    return reporter.finish(status, **fields)
