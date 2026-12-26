from __future__ import annotations
import sys
from pathlib import Path
from typing import Callable, TextIO
from .. import outputstore
from .result import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES, exit_for, format_result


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
        store: outputstore.OutputStore | None = None,
        label: str = "",
    ) -> None:
        self._stream = stream if stream is not None else sys.stdout
        self._max_lines = max_lines
        self._max_bytes = max_bytes
        self._overflow_path = overflow_path
        self._store = store
        self._label = label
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

    def _fit_stored(self) -> tuple[list[str], int]:
        """(lines to print, omitted count) for a body the store keeps
        whole.

        Everything printed before the note stays inside both budgets,
        the two block markers included (the note and the RESULT line
        sit outside, as they always have). The head and the tail
        split what the verdict block does not use. Verdict lines are
        picked from the omitted middle (the head's third to the
        tail's third) on the producing command's own verdict
        vocabulary (see ``outputstore.verdict_lines``); one already
        served by the head or the tail is not repeated. Trimming —
        for either budget — takes the tail first, then the head,
        then the verdict block: the verdicts are the last thing the
        surface gives up.
        """
        lines = self._lines
        total = len(lines)
        third = max(1, self._max_lines // 3)
        middle = lines[third : max(third, total - third)]
        verdict_total = outputstore.count_verdict_lines(middle)
        verdicts = outputstore.verdict_lines(middle)
        rest = max(0, self._max_lines - len(verdicts))
        head = lines[: rest // 2 + rest % 2]
        # The tail starts after the head ends: a body that overflows
        # on bytes alone (few, long lines) must not serve a line twice.
        tail = lines[max(len(head), total - rest // 2) :] if rest // 2 else []
        served = set(head) | set(tail)
        verdicts = [text for text in verdicts if text not in served]

        def assemble() -> list[str]:
            out = list(head)
            if verdicts:
                out.append(
                    f"... verdict lines from the omitted body "
                    f"({len(verdicts)} of {verdict_total}):"
                )
                out += verdicts
            if tail:
                out.append("... tail of the body:")
                out += tail
            return out

        def cost(block: list[str]) -> int:
            return sum(len(text.encode("utf-8")) + 1 for text in block)

        printed = assemble()
        while len(printed) > self._max_lines or cost(printed) > self._max_bytes:
            if tail:
                tail.pop(0)
            elif head:
                head.pop()
            elif verdicts:
                verdicts.pop()
            else:
                break
            printed = assemble()
        omitted = total - len(head) - len(verdicts) - len(tail)
        return printed, omitted

    def finish(self, status: str, **fields: object) -> int:
        """Print the budgeted body, a truncation note if needed, then RESULT.

        Returns the exit code for the status. If body lines were omitted and
        an overflow path was given, the full body is written there and the
        note names it as ``detail=<path>``. If a store was given instead,
        the body is stored whole and the caller is served the head, the
        omitted middle's verdict lines and the tail; the note names the
        handle as ``output=<handle>`` and the stored body as
        ``detail=<path>``.
        """
        kept, omitted = self._fit()
        if omitted and self._store is not None:
            handle = self._store.put(self._lines, self._label)
            printed, omitted = self._fit_stored()
            for text in printed:
                print(text, file=self._stream)
            print(
                f"... {omitted} line(s) omitted (stdout budget) "
                f"output={handle} detail={self._store.entry_path(handle)}",
                file=self._stream,
            )
            print(format_result(status, **fields), file=self._stream)
            return exit_for(status)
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
    store: outputstore.OutputStore | None = None,
    label: str = "",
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
        store=store,
        label=label,
    )
    status, fields = body(reporter)
    return reporter.finish(status, **fields)
