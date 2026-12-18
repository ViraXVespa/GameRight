"""The expectation checks' core (issue #1044).

One core under the sweep family's two expectation checks,
``sweep read-back`` and ``sweep stale``: fetch a surface,
compare it against an expectation, report the mismatches
in plain words. Everything here is deterministic — the
same surface text and the same expectation always produce
the same report — and read-only: nothing in this module
writes to any surface, file, or socket it reads from.

A *surface* is named by the caller, never enumerated by
convention: a local file path, or an ``http(s)`` URL for a
published page (a wiki page, a store page). The fetch is
the one seam: ``fetch_surface`` reads the file or makes
the GET, and a surface that cannot be fetched comes back
as a named problem, never an exception — the handler
prints the state and the remaining surfaces complete.

The comparisons are literal, in the family's discipline
(the pattern corpus's rule, docs/sweep.md): text is
compared as written, line by line over universal
newlines — a trailing final newline ends the last line
and is not itself an extra line — and whitespace is
significant. A normalized comparison would widen what
the caller wrote, silently; these checks exist to catch
exactly the differences a normalizer would hide.

The read-back comparison walks the two texts with
``difflib``'s sequence matcher (autojunk off, so the
reading is a pure function of the two texts) and reports
each differing line with its line number and both
readings, each line standing in one text with no
counterpart in the other, and nothing else. The stale
scan is a literal substring search per line: one hit per
(retired term, line) pair, the line printed whole.
"""
from __future__ import annotations

import difflib
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

USER_AGENT = "gameright-sweep-check"
FETCH_TIMEOUT = 30


@dataclass(frozen=True)
class Fetched:
    """One surface's fetch: its text, or the named problem."""

    name: str
    text: str | None
    problem: str | None


@dataclass(frozen=True)
class DiffLine:
    """One reported difference between intended and published.

    ``kind`` is ``differs`` (both lines stand, at the paired
    numbers), ``missing`` (an intended line stands nowhere
    in the published text) or ``added`` (a published line
    stands with no intended line behind it).
    """

    kind: str
    intended_no: int | None
    published_no: int | None
    intended: str | None
    published: str | None


@dataclass(frozen=True)
class StaleHit:
    """One retired term standing on one line of one surface."""

    term: str
    line_no: int
    line: str


def is_url(name: str) -> bool:
    return name.startswith(("http://", "https://"))


def fetch_surface(name: str, *, opener=None) -> Fetched:
    """Fetch one named surface: a URL's page, or a file's text.

    ``opener`` is the test seam — a callable taking the
    request and returning a readable response. A surface
    that cannot be fetched (a missing file, an HTTP error,
    a timeout, bytes that are not UTF-8 text) returns its
    problem in plain words; this function raises nothing.
    """
    if is_url(name):
        request = urllib.request.Request(
            name, headers={"User-Agent": USER_AGENT}
        )
        open_url = opener or urllib.request.urlopen
        try:
            with open_url(request, timeout=FETCH_TIMEOUT) as response:
                raw = response.read()
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            return Fetched(name, None, f"the fetch failed ({exc})")
    else:
        try:
            raw = Path(name).expanduser().read_bytes()
        except OSError as exc:
            return Fetched(name, None, f"the file cannot be read ({exc})")
    try:
        return Fetched(name, raw.decode("utf-8"), None)
    except UnicodeDecodeError as exc:
        return Fetched(name, None, f"the surface is not UTF-8 text ({exc})")


def split_lines(text: str) -> list[str]:
    """The text as its lines: universal newlines, and a
    trailing final newline ends the last line rather than
    standing as an extra empty one."""
    return text.splitlines()


def diff_lines(intended: str, published: str) -> list[DiffLine]:
    """Every difference between the intended and published
    texts, in standing order. An empty list is an exact
    read-back."""
    mine = split_lines(intended)
    theirs = split_lines(published)
    matcher = difflib.SequenceMatcher(None, mine, theirs, autojunk=False)
    report: list[DiffLine] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag in ("replace", "delete"):
            for k in range(i2 - i1):
                if tag == "replace" and k < j2 - j1:
                    report.append(DiffLine(
                        "differs", i1 + k + 1, j1 + k + 1,
                        mine[i1 + k], theirs[j1 + k],
                    ))
                else:
                    report.append(DiffLine(
                        "missing", i1 + k + 1, None, mine[i1 + k], None,
                    ))
        if tag == "replace":
            for k in range(i2 - i1, j2 - j1):
                report.append(DiffLine(
                    "added", None, j1 + k + 1, None, theirs[j1 + k],
                ))
        elif tag == "insert":
            for k in range(j2 - j1):
                report.append(DiffLine(
                    "added", None, j1 + k + 1, None, theirs[j1 + k],
                ))
    return report


def diff_report_lines(diffs: list[DiffLine]) -> list[str]:
    """The differences as plain-words report lines."""
    lines: list[str] = []
    for diff in diffs:
        if diff.kind == "differs":
            lines.append(
                f"  line {diff.published_no} differs from intended "
                f"line {diff.intended_no}:"
            )
            lines.append(f"    intended:  {diff.intended}")
            lines.append(f"    published: {diff.published}")
        elif diff.kind == "missing":
            lines.append(
                f"  intended line {diff.intended_no} stands nowhere in "
                f"the published surface: {diff.intended}"
            )
        else:
            lines.append(
                f"  published line {diff.published_no} stands with no "
                f"intended line behind it: {diff.published}"
            )
    return lines


def parse_terms(text: str) -> tuple[list[str], str]:
    """The retired-terms list an authored file declares.

    One term per line, verbatim — the line as written, its
    ending removed — because matching is literal: the list
    carries its variants explicitly, exactly as the
    pattern corpus does. Blank lines (empty, or whitespace
    alone) declare nothing and are skipped; a term listed
    twice is one term. Returns the terms and a problem —
    a list naming no terms is the caller's error, named
    here so the handler can refuse before any fetch.
    """
    terms: list[str] = []
    for line in split_lines(text):
        if not line.strip():
            continue
        if line not in terms:
            terms.append(line)
    if not terms:
        return [], "the retired-terms list names no terms"
    return terms, ""


def find_stale(text: str, terms: list[str]) -> list[StaleHit]:
    """Every retired term standing in the text: one hit
    per (term, line) pair, in line order, terms in their
    declared order within a line."""
    hits: list[StaleHit] = []
    for line_no, line in enumerate(split_lines(text), start=1):
        for term in terms:
            if term in line:
                hits.append(StaleHit(term, line_no, line))
    return hits
