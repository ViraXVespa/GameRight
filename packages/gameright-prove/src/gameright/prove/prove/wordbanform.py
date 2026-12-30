"""wordbanform — the served-body form of the word-ban
command (GR #2725).

The Author's output principle: a command's default output
is its verdict; detail is the exception — carried when the
verdict is a failure, or produced when a flag asks for it.
The check's `Found` lines are the machine record the
umbrella and the job run compose from (they call
`word_ban` directly and read its status and fields), and
that record stands whole. What the standalone command
*serves* as its default body is this form:

  the header, the clean line with its reported count
  carried as a count, a counts line in the fields' own
  terms, and a pointer to the flag that serves the whole
  census.

What the form holds back is the reported ground's hit
lines: the census of ground a standing card owns, printed
on every passing run — 94–95 lines on the sweep's read,
over the contract's line budget on every run, so the
served form always omitted the middle of the set it
printed. On a pass those lines are a population, not an
exception: the reported count is their account, and the
lines themselves stand behind `--all`, byte-identical to
the standing body.

A failure serves as composed: the judged hit lines are
the exception, and the curing seat's working set — they
stand in full beside the closing line and the failing
classes' reasons. INFO and the refusals (no config, no
classes, a config that does not stand) serve as composed
too: no census was taken, and the body is already its
verdict's own explanation.
"""
from __future__ import annotations

from gameright.core.found import Found

_COUNT_KEYS = ("checked", "hits", "files", "reported", "classes")


def _counts_line(found: Found) -> str:
    parts = [
        f"{key}={found.fields[key]}"
        for key in _COUNT_KEYS
        if key in found.fields
    ]
    return "counts: " + " ".join(parts)


def verdict_body(found: Found) -> Found:
    """``found`` with its lines in the verdict form, for the
    standalone command's boundary. Status and fields stand
    exactly as the census composed them; only the served
    lines change. A run that is not a clean pass — a
    failure, an INFO, a refusal — stands as composed."""
    if found.status != "PASS" or "error" in found.fields:
        return found
    reported = found.fields.get("reported", 0)
    if not reported:
        return found
    lines = [
        found.lines[0],
        "Clean in judged hand text; "
        f"{reported} occurrence(s) on reported ground.",
        _counts_line(found),
        "population: the whole census stands behind --all",
    ]
    return Found(lines=lines, status=found.status, fields=found.fields)
