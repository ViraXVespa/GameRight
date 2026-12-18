"""``gameright sweep read-back`` and ``gameright sweep stale``:
the handlers (issue #1044).

The doors into ``sweepcheck``'s fetch-compare-report
core — the sweep family's expectation-based counterpart
to the prose and credential sweeps. Both checks are
read-only: they fetch the surfaces the caller names (a
local file, or a published page by its URL), compare
against the caller's expectation, and print the report.
Nothing is edited, excised, or written anywhere; a fix
is the caller's act on the report.

``read-back`` closes the loop on a landed edit: the
published surface against the intended text (the staging
copy the edit was made from). An exact read-back is a
PASS; every differing line is named with its number and
both readings, and the run is a FAIL — the landing is
not verified until the published surface reads back as
intended. ``stale`` makes a retirement take effect: a
declared list of retired terms against a named set of
surfaces, every standing occurrence reported with its
surface and line; a clean set is a PASS, any standing
occurrence a FAIL.

An unfetchable surface is a named state in the report,
never a silent skip and never a crash: the remaining
surfaces complete, and the run is a FAIL, because a
surface that could not be checked stands unverified.
Empty inputs are the caller's error, refused in plain
words before any fetch: no surface named, an intended
text that cannot be read or stands empty, a terms list
that cannot be read or names no terms.

The checks read only what the caller names — a file or
a public page — and act on no board, so no source-control
or read-only posture stands them down; they need no
``gh`` and no token.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``sweep read-back`` and ``sweep stale`` are **read**s —
they fetch and report, and write nothing.
"""
from __future__ import annotations

from pathlib import Path

from . import sweepcheck


def read_back(ctx) -> tuple[str, dict]:
    """Handler for ``gameright sweep read-back``."""
    surface = str(getattr(ctx.args, "surface", "") or "").strip()
    intended_arg = str(getattr(ctx.args, "intended", "") or "").strip()

    def refuse(message: str, error: str) -> tuple[str, dict]:
        ctx.out.line(f"sweep read-back: {message}")
        return "FAIL", {"error": error}

    if not surface:
        return refuse(
            "the check names a surface (--surface FILE or URL). "
            "Nothing was checked.", "bad-surface")
    if not intended_arg:
        return refuse(
            "the check names the intended text (--intended FILE). "
            "Nothing was checked.", "bad-intended")
    try:
        intended_text = Path(intended_arg).expanduser().read_text(
            encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return refuse(
            f"the intended text at {intended_arg} cannot be read "
            f"({exc}). Nothing was checked.", "bad-intended")
    if not intended_text.strip():
        return refuse(
            f"the intended text at {intended_arg} is empty — an "
            "empty intention verifies nothing. Nothing was checked.",
            "empty-intended")

    fetched = sweepcheck.fetch_surface(surface)
    if fetched.problem is not None:
        ctx.out.line(
            f"sweep read-back: {surface} could not be fetched "
            f"({fetched.problem}) — it stands unverified.")
        return "FAIL", {"error": "surface-unfetchable",
                        "surface": surface}
    assert fetched.text is not None
    diffs = sweepcheck.diff_lines(intended_text, fetched.text)
    if not diffs:
        lines = len(sweepcheck.split_lines(fetched.text))
        ctx.out.line(
            f"read-back over {surface}: the published surface "
            f"stands exactly as intended ({lines} line(s)).")
        return "PASS", {"surface": surface, "lines": lines,
                        "mismatches": 0}
    ctx.out.line(
        f"read-back over {surface}: {len(diffs)} line(s) differ "
        "from the intended text:")
    for line in sweepcheck.diff_report_lines(diffs):
        ctx.out.line(line)
    return "FAIL", {"surface": surface, "mismatches": len(diffs)}


def stale(ctx) -> tuple[str, dict]:
    """Handler for ``gameright sweep stale``."""
    terms_arg = str(getattr(ctx.args, "terms", "") or "").strip()
    surfaces = [str(s) for s in
                (getattr(ctx.args, "surface", None) or [])]

    def refuse(message: str, error: str) -> tuple[str, dict]:
        ctx.out.line(f"sweep stale: {message}")
        return "FAIL", {"error": error}

    if not terms_arg:
        return refuse(
            "the sweep names a retired-terms list (--terms FILE). "
            "Nothing was swept.", "bad-terms")
    try:
        terms_text = Path(terms_arg).expanduser().read_text(
            encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return refuse(
            f"the retired-terms list at {terms_arg} cannot be read "
            f"({exc}). Nothing was swept.", "bad-terms")
    terms, problem = sweepcheck.parse_terms(terms_text)
    if problem:
        return refuse(
            f"the retired-terms list at {terms_arg} names no "
            "terms — a sweep over no terms is a caller's error, "
            "not a clean report. Nothing was swept.", "empty-terms")
    if not surfaces:
        return refuse(
            "the sweep names at least one surface (--surface FILE "
            "or URL). Nothing was swept.", "no-surface")

    occurrences = 0
    unchecked = 0
    for name in surfaces:
        fetched = sweepcheck.fetch_surface(name)
        if fetched.problem is not None:
            unchecked += 1
            ctx.out.line(
                f"{name}: could not be fetched ({fetched.problem}) "
                "— it stands unchecked.")
            continue
        assert fetched.text is not None
        for hit in sweepcheck.find_stale(fetched.text, terms):
            occurrences += 1
            ctx.out.line(
                f"  {name} line {hit.line_no} [{hit.term}]: {hit.line}")
    ctx.out.line(
        f"sweep stale over {len(surfaces)} surface(s): "
        f"{occurrences} standing occurrence(s) of {len(terms)} "
        f"retired term(s), {unchecked} surface(s) unchecked.")
    fields = {"surfaces": len(surfaces), "terms": len(terms),
              "occurrences": occurrences, "unchecked": unchecked}
    if occurrences:
        return "FAIL", fields
    if unchecked:
        return "FAIL", {"error": "surface-unfetchable", **fields}
    return "PASS", fields
