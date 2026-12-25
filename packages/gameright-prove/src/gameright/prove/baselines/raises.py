from __future__ import annotations
import re
from .baselineform import _recorded_size


_ISSUE_REF = re.compile(r"^#\d+$")


def _size_raise_moves(
    prior: dict[str, dict], over: dict[str, int]
) -> list[tuple[str, int | None, int]]:
    """[(path, from, to)] — the upward moves a re-save of the
    size baseline would make against the standing records:
    every entry the baseline never recorded (from is None —
    new debt entering the record) and every recorded entry
    whose new size stands above its recorded size. Falls and
    exact standings are not moves."""
    moves: list[tuple[str, int | None, int]] = []
    for path in sorted(over):
        record = prior.get(path)
        if record is None:
            moves.append((path, None, over[path]))
            continue
        before = _recorded_size(record)
        if before is not None and over[path] > before:
            moves.append((path, before, over[path]))
    return moves


def _allowance_problem(allowance: tuple[str, str]) -> str:
    """Why an allowance cannot authorise a raise, or "" — an
    allowance is a reason stated and an issue named, in the
    pawl's record shape; anything less is not a record."""
    reason, issue = allowance
    if not isinstance(reason, str) or not reason.strip():
        return (
            "--allow-raise states no reason: a deliberate raise "
            "lands with its reason written on the entry, or it "
            "does not land. Nothing was written."
        )
    if not isinstance(issue, str) or not _ISSUE_REF.match(issue.strip()):
        return (
            f"--raise-issue must name the authorising issue in "
            f"the form #1234, got {issue!r}: a deliberate raise "
            "lands under an issue a reader can open, or it does "
            "not land. Nothing was written."
        )
    return ""


def _raise_refusal_lines(
    rel: str,
    size_moves: list[tuple[str, int | None, int]],
    dupe_moves: list[tuple[str, list[str] | None, list[str]]],
) -> list[str]:
    """The never-up refusal, one plain-words line per upward
    move the re-save would have made, each naming the baseline,
    the entry, and the old and new values, and the way
    forward: the expected remedy first (trim or split the
    file to within its recorded claim; resolve the
    duplicate), and the raise standing beside it as the
    named exception, its mechanics unchanged. The landing
    derivation's beyond-claim refusal returns these same
    lines, so both surfaces that fire name the remedy."""
    lines: list[str] = []
    for path, frm, to in size_moves:
        if frm is None:
            lines.append(
                f"{rel}: {path} is a new baseline entry at {to} "
                "bytes — a new entry is an upward move, and "
                "baselines only ever move down. The remedy is "
                "to trim or split the file so it measures "
                "under the limit; the exception is a "
                "deliberate raise, recorded in this same save "
                "with --allow-raise \"<reason>\" "
                "--raise-issue #<issue>."
            )
        else:
            lines.append(
                f"{rel}: {path} would rise {frm} -> {to} bytes "
                "in this re-save — baselines only ever move "
                "down. The remedy is to trim or split the "
                "file so it measures within its recorded "
                "claim; the exception is a deliberate raise, "
                "recorded in this same save with "
                "--allow-raise \"<reason>\" --raise-issue #<issue>."
            )
    for base, frm, to in dupe_moves:
        if frm is None:
            lines.append(
                f"{rel}: {base} is a new duplicate-basename "
                f"entry ({' | '.join(to)}) — a new entry is an "
                "upward move, and baselines only ever move "
                "down. The remedy is to resolve the "
                "duplicate; the exception is a deliberate "
                "raise, recorded in this same save with "
                "--allow-raise "
                "\"<reason>\" --raise-issue #<issue>."
            )
        else:
            lines.append(
                f"{rel}: the duplicate basename {base} would "
                f"stand at more paths than recorded "
                f"({' | '.join(frm)} -> {' | '.join(to)}) in "
                "this re-save — baselines only ever move down. "
                "The remedy is to resolve the added paths; "
                "the exception is a deliberate raise, "
                "recorded in this same save with "
                "--allow-raise \"<reason>\" --raise-issue #<issue>."
            )
    return lines
