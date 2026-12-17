"""The figures check: a filing's claimed counts,
verified against the record files they claim about
(issue #1046).

Verification work across the house repeatedly turns on
figures an agent extracted by reading files by eye —
and the errors live exactly there. Two live specimens
from the Isekai desk's Session 8 witnessings (December
2026): a filing claiming 20 mechanism-fired pairs where
its own registry held 19 entries with receipts (50
receipts in all; one entry armed never and fired
never), and a headline count whose parenthesized
components summed to 2 less than the headline. Both
were caught by hand-counting, at agent-attention
prices, in work whose whole point was checking counts.
The extraction is fully deterministic; only the pricing
of a disagreement is judgment, and that stays with the
agent reading the output. This check is the extraction,
mechanized: it reports counts, it does not price them.

**What it extracts.** Given source record files, the
check extracts the counts they actually contain and
prints each figure with the file and the line or key
path it came from:

- **JSON registries** (a ``.json`` source): every list
  in the tree yields a count figure named by its key
  path (``entries``, ``passes[2].receipts``); every
  numeric leaf (booleans are not numbers here) yields a
  figure named by its key path; and over a list of
  record objects, each field the records carry yields a
  total figure named ``<path>[].<field>`` — the sum of
  the field's list lengths, or of its numeric values,
  over the entries carrying it. A field that is a list
  in one entry and a number in another yields no total:
  no blended figure is invented over the per-entry
  figures. A root-level list is
  named ``entries``; a root-level number, ``value``. A
  list of scalars yields its count alone — its elements
  are not figures. A ``.json`` source that does not
  parse is a source that could not be read.
- **Markdown tables** (any other source): a pipe table
  (a header row, a ``---`` separator row, data rows)
  yields a ``table <n> rows`` figure (its data-row
  count) and, for each column whose data cells all
  parse as numbers (commas stand as thousand
  separators; an empty cell is not a zero, so one empty
  cell takes the column out), a ``table <n> sum of
  <header>`` figure. Tables are numbered in file order;
  a figure's provenance is the header row's line.
- **Denominated verdict lines** (markdown, outside
  tables): a line whose whole content is a label and a
  count — ``Label: 19``, bulleted or with the label in
  bold, the label opening with a letter and carrying no
  colon of its own. A headline may carry its components
  in parentheses — ``Label: 20 (12 + 8)`` — and then the
  components are extracted too, and the source is
  checked against itself: components that do not sum to
  the headline are a **self-disagreement**, flagged on
  the line they stand on. A parenthesized tail that is
  not a sum of numbers is not a denominated form, and
  the line yields no figure.

**The claimed figures.** ``--claims PATH`` names the
filing's claims, one per line: ``<name> = <figure>``,
or ``<file> :: <name> = <figure>`` to name the figure
in one source file (matched by the file's base name).
Blank lines and ``#`` comments are skipped; a line in
neither form is a **malformed claim**, named with its
line — never guessed into a claim. Each claim is
printed beside the extracted figure it names: a claim
whose figure differs is a **claim-mismatch**; a claim
naming no extracted figure is an **unmatched claim**;
a claim whose name stands more than once across the
sources is an **ambiguous claim**, since no single
extracted figure answers it. Disagreements are flagged
and nothing else is asserted — the check reports
counts, it does not price them.

**The verdict.** The section's state is ``agree``
when claims were supplied and every one matches,
``extracted`` when no claims were supplied and the
figures stand printed, ``disagreed`` when any
disagreement stands, and ``unverified`` when a source
could not be read — or when a source yields no figures
at all in the shapes this check reads: a named record
that reads as nothing is a format that may have
drifted, and a vacuous agreement over it would be the
family's founding failure in a new coat. The run
passes on ``agree`` and ``extracted`` and fails
otherwise. A claims file that cannot be read leaves
the run unverified with the problem named — no filing
is ever compared against an unread claims file.

The check is standalone, like receipts-check and
gates-check: its inputs are the files it is handed —
no config is loaded, no board is read, no watermark
moves — and it is read-only over the records it
checks: every run re-reads the live sources and
writes nothing.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status figures-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .found import Found
from .statuspacket import _iso

PROVENANCE = (
    "the source records read at {at}: {files}; every "
    "figure extracted from that one read of each file — "
    "the records are verified, never edited"
)

_NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_LABELLED_RE = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*)?"
    r"([A-Za-z][A-Za-z0-9 .\-/&]*?)"
    r"(?:\*\*)?\s*:\s*(-?\d[\d,]*(?:\.\d+)?)"
    r"(?:\s*\(([^)]*)\))?\s*$"
)
_CLAIM_RE = re.compile(
    r"^(?:(?P<file>.+?)\s*::\s*)?(?P<name>.+?)"
    r"\s*=\s*(?P<figure>-?\d[\d,]*(?:\.\d+)?)\s*$"
)
_SEPARATOR_CELL_RE = re.compile(r":?-{3,}:?")


def _number(text: str) -> int | float:
    """A denominated number's value: commas are thousand
    separators, a decimal point makes it a float, and an
    integral float reads back as an int — the figure the
    record carries, in its own terms."""
    value = float(text.replace(",", ""))
    return int(value) if value == int(value) else value


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(
        value, bool
    )


# ---------------------------------------------------------------------------
# the JSON walk — pure over the parsed value.
# ---------------------------------------------------------------------------


def _walk_json(value: object, path: str, out: list[dict]) -> None:
    """Every figure in one parsed JSON value, named by
    key path: a list's length, a numeric leaf's value,
    and — over a list of record objects — each field's
    total over the entries carrying it, named
    ``<path>[].<field>``. A list of scalars yields its
    count alone."""
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            _walk_json(item, child, out)
        return
    if isinstance(value, list):
        out.append(
            {"name": path, "value": len(value), "where": "key path"}
        )
        records = [item for item in value if isinstance(item, dict)]
        if records:
            for index, item in enumerate(value):
                if isinstance(item, dict):
                    _walk_json(item, f"{path}[{index}]", out)
            totals: dict[str, list] = {}
            for item in records:
                for key, field in item.items():
                    if isinstance(field, list):
                        kind, add = "list", len(field)
                    elif _is_number(field):
                        kind, add = "number", field
                    else:
                        continue
                    standing = totals.setdefault(key, [kind, 0])
                    if standing[0] == kind:
                        standing[1] += add
                    else:
                        # A field that is a list in one
                        # entry and a number in another has
                        # no single total: the per-entry
                        # figures stand, and no blended
                        # figure is invented over them.
                        standing[0] = "mixed"
            for key in sorted(totals):
                kind, total = totals[key]
                if kind == "mixed":
                    continue
                out.append(
                    {
                        "name": f"{path}[].{key}",
                        "value": total,
                        "where": "key path",
                    }
                )
        elif any(isinstance(item, list) for item in value):
            for index, item in enumerate(value):
                if isinstance(item, list):
                    _walk_json(item, f"{path}[{index}]", out)
        return
    if _is_number(value):
        out.append(
            {"name": path, "value": value, "where": "key path"}
        )


def extract_json(text: str) -> list[dict]:
    """The figures in one JSON source's text. Raises
    ``ValueError`` on text that does not parse — the
    caller names the source unread."""
    data = json.loads(text)
    figures: list[dict] = []
    if isinstance(data, list):
        _walk_json(data, "entries", figures)
    elif isinstance(data, dict):
        _walk_json(data, "", figures)
    elif _is_number(data):
        figures.append(
            {"name": "value", "value": data, "where": "key path"}
        )
    return figures


# ---------------------------------------------------------------------------
# the markdown read — tables and denominated verdict lines.
# Pure over the source's text.
# ---------------------------------------------------------------------------


def _cells(line: str) -> list[str]:
    """One pipe row's cells, trimmed: the framing pipes
    are not cells."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def _is_separator(line: str) -> bool:
    if "|" not in line:
        return False
    cells = _cells(line)
    return bool(cells) and all(
        _SEPARATOR_CELL_RE.fullmatch(cell) for cell in cells
    )


def extract_markdown(text: str) -> tuple[list[dict], list[dict]]:
    """(figures, self-disagreements) in one markdown
    source's text: each pipe table's row count and
    numeric column sums, and each denominated verdict
    line's count — a headline whose parenthesized
    components do not sum to it standing as a
    self-disagreement beside the figures."""
    figures: list[dict] = []
    disagreements: list[dict] = []
    lines = text.splitlines()
    in_table: set[int] = set()
    table_no = 0
    index = 0
    while index < len(lines):
        if (
            "|" in lines[index]
            and index + 1 < len(lines)
            and _is_separator(lines[index + 1])
        ):
            header = _cells(lines[index])
            rows: list[list[str]] = []
            cursor = index + 2
            while cursor < len(lines) and "|" in lines[cursor]:
                if lines[cursor].strip():
                    rows.append(_cells(lines[cursor]))
                cursor += 1
            if header:
                table_no += 1
                where = f"line {index + 1}"
                figures.append(
                    {
                        "name": f"table {table_no} rows",
                        "value": len(rows),
                        "where": where,
                    }
                )
                for column, title in enumerate(header):
                    cells = [
                        row[column]
                        for row in rows
                        if column < len(row)
                    ]
                    if not cells or not all(
                        _NUMBER_RE.fullmatch(cell) for cell in cells
                    ):
                        continue
                    total: int | float = 0
                    for cell in cells:
                        total += _number(cell)
                    figures.append(
                        {
                            "name": (
                                f"table {table_no} sum of "
                                f"{title or f'column {column + 1}'}"
                            ),
                            "value": total,
                            "where": where,
                        }
                    )
                in_table.update(range(index, cursor))
                index = cursor
                continue
        index += 1
    for lineno, line in enumerate(lines, start=1):
        if lineno - 1 in in_table:
            continue
        match = _LABELLED_RE.match(line)
        if not match:
            continue
        label = match.group(1).strip()
        headline = _number(match.group(2))
        tail = match.group(3)
        components: list[int | float] | None = None
        if tail is not None:
            parts = [part.strip() for part in tail.split("+")]
            if not all(_NUMBER_RE.fullmatch(part) for part in parts):
                # A parenthesized tail that is not a sum
                # of numbers is not a denominated form:
                # the line yields no figure.
                continue
            components = [_number(part) for part in parts]
        figures.append(
            {
                "name": label,
                "value": headline,
                "where": f"line {lineno}",
            }
        )
        if components is not None:
            total = sum(components)
            if total != headline:
                disagreements.append(
                    {
                        "kind": "self-disagreement",
                        "detail": (
                            f"line {lineno}: {label} reads "
                            f"{headline}, but its components "
                            f"({' + '.join(str(c) for c in components)}) "
                            f"sum to {total}"
                        ),
                    }
                )
    return figures, disagreements


# ---------------------------------------------------------------------------
# the claims read — pure over the claims file's text.
# ---------------------------------------------------------------------------


def parse_claims(text: str) -> tuple[list[dict], list[dict]]:
    """(claims, malformed) from one claims file's text:
    ``<name> = <figure>`` per line, or ``<file> ::
    <name> = <figure>`` naming the figure in one source
    file. Blank lines and ``#`` comments are skipped; a
    line in neither form is malformed, named with its
    line — never guessed into a claim."""
    claims: list[dict] = []
    malformed: list[dict] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _CLAIM_RE.match(line)
        if not match:
            malformed.append(
                {
                    "kind": "malformed-claim",
                    "detail": (
                        f"claims line {lineno} does not parse "
                        f"({line!r}) — a claim line is "
                        "'<name> = <figure>', or '<file> :: "
                        "<name> = <figure>'"
                    ),
                }
            )
            continue
        claims.append(
            {
                "file": (match.group("file") or "").strip(),
                "name": match.group("name").strip(),
                "figure": _number(match.group("figure")),
                "line": lineno,
            }
        )
    return claims, malformed


# ---------------------------------------------------------------------------
# the verdict — pure over the reads it is handed.
# ---------------------------------------------------------------------------


def compute_section(
    sources: list[dict],
    claims: list[dict],
    malformed: list[dict],
    claims_problem: str,
    moment: datetime,
) -> dict:
    """The check's section over its reads: one record
    per source (``{"path", "figures", "problem"}``, a
    problem naming the source that could not be read),
    the claims and their malformed lines, and the
    claims file's own problem when it could not be
    read. Claims are judged against the extracted
    figures: a mismatch, an unmatched name, an
    ambiguous name — each a disagreement, named. The
    state is ``unverified`` when any source went
    unread, yielded no figures, or the claims file
    could not be read; ``disagreed`` when any
    disagreement stands; ``agree`` when claims were
    supplied and all match; ``extracted`` when none
    were."""
    figures: list[dict] = []
    disagreements: list[dict] = list(malformed)
    any_unread = bool(claims_problem)
    for source in sources:
        if source.get("problem"):
            any_unread = True
            continue
        if not source["figures"]:
            any_unread = True
        for own in source.get("self_disagreements", []):
            disagreements.append(
                {
                    "kind": own["kind"],
                    "detail": f"{source['path']}: {own['detail']}",
                }
            )
        for figure in source["figures"]:
            figures.append({**figure, "source": source["path"]})
    for claim in claims:
        named = claim["name"]
        candidates = [
            figure
            for figure in figures
            if figure["name"] == named
            and (
                not claim["file"]
                or Path(figure["source"]).name == claim["file"]
            )
        ]
        if not candidates:
            disagreements.append(
                {
                    "kind": "unmatched-claim",
                    "detail": (
                        f"claims {named} = {claim['figure']}, "
                        "but no source carries a figure of "
                        "that name"
                    ),
                }
            )
        elif len(candidates) > 1:
            disagreements.append(
                {
                    "kind": "ambiguous-claim",
                    "detail": (
                        f"claims {named} = {claim['figure']}, "
                        f"but the name stands {len(candidates)} "
                        "times across the sources, so no "
                        "single extracted figure answers it"
                    ),
                }
            )
        elif candidates[0]["value"] != claim["figure"]:
            disagreements.append(
                {
                    "kind": "claim-mismatch",
                    "detail": (
                        f"claims {named} = {claim['figure']}, "
                        f"but {candidates[0]['source']} "
                        f"carries {candidates[0]['value']} "
                        f"({candidates[0]['where']})"
                    ),
                }
            )
    if any_unread:
        state = "unverified"
    elif disagreements:
        state = "disagreed"
    elif claims:
        state = "agree"
    else:
        state = "extracted"
    return {
        "state": state,
        "sources": sources,
        "figures": figures,
        "claims": claims,
        "disagreements": disagreements,
        "claims_problem": claims_problem,
        "counts": {
            "sources": len(sources),
            "figures": len(figures),
            "claims": len(claims),
            "disagreements": len(disagreements),
        },
        "provenance": PROVENANCE.format(
            at=_iso(moment),
            files=", ".join(source["path"] for source in sources),
        ),
    }


# ---------------------------------------------------------------------------
# the section's plain-words lines.
# ---------------------------------------------------------------------------


def section_lines(section: dict) -> list[str]:
    """The extraction in plain words: every figure with
    the file and line or key path it came from, every
    disagreement named with its reason, every unread or
    figureless source named — and the state itself
    stated. The check reports counts; it does not price
    them."""
    lines: list[str] = []
    for source in section["sources"]:
        path = source["path"]
        if source.get("problem"):
            lines.append(
                f"Figures check: {path} could not be read "
                f"({source['problem']}), so its figures are "
                "unverified — the check cannot say what "
                "counts that record carries."
            )
            continue
        if not source["figures"]:
            lines.append(
                f"Figures check: {path} carries no figures "
                "in the shapes this check reads (a JSON "
                "registry's lists and numbers, a markdown "
                "table's rows and sums, a verdict line's "
                "labelled count) — its format may have "
                "drifted, or it is not a record this check "
                "reads, so its figures are unverified."
            )
            continue
        for figure in source["figures"]:
            lines.append(
                f"Figures check: {path}: {figure['name']} = "
                f"{figure['value']} ({figure['where']})."
            )
    if section["claims_problem"]:
        lines.append(
            f"Figures check: the claims file could not be "
            f"read ({section['claims_problem']}), so no "
            "claim was compared — a filing is never judged "
            "against an unread claims file."
        )
    for disagreement in section["disagreements"]:
        lines.append(
            f"Figures check: disagreement — "
            f"{disagreement['detail']}."
        )
    counts = section["counts"]
    state = section["state"]
    if state == "agree":
        lines.append(
            f"Figures check: all {counts['claims']} claimed "
            f"figure(s) match the {counts['figures']} figure(s) "
            "the sources carry — the filing's counts agree "
            "with its records."
        )
    elif state == "extracted":
        lines.append(
            f"Figures check: {counts['figures']} figure(s) "
            "stand extracted from the sources above, and "
            "no claimed figures were supplied to compare "
            "them against."
        )
    elif state == "disagreed":
        lines.append(
            "Figures check: the disagreements above stand "
            "between the filing's claimed figures and the "
            "counts its records carry — the check reports "
            "them; pricing them is the reader's work."
        )
    else:
        lines.append(
            "Figures check: a source above could not be "
            "read or carried no figures, so the counts "
            "are unverified — no agreement should be taken "
            "from a record this run did not read."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — the files it is handed, re-read
# fresh; nothing written, no watermark, no config.
# ---------------------------------------------------------------------------


def _read_source(path: Path) -> dict:
    """One source's read: its figures, extracted in the
    source's own shape — JSON for a ``.json`` file,
    markdown otherwise — or the problem that left it
    unread, named. A markdown source's
    self-disagreements ride on the record beside its
    figures."""
    record: dict = {"path": str(path), "figures": [], "problem": ""}
    if not path.is_file():
        record["problem"] = "the path is not a file"
        return record
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        record["problem"] = "the file cannot be read as UTF-8 text"
        return record
    if path.suffix.lower() == ".json":
        try:
            figures = extract_json(text)
        except ValueError:
            record["problem"] = "the file does not parse as JSON"
            return record
        record["figures"] = figures
        return record
    figures, disagreements = extract_markdown(text)
    record["figures"] = figures
    record["self_disagreements"] = disagreements
    return record


def run_figures_check(
    source_paths: list[Path],
    claims_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    source records and, when given, one claims file.
    Every file is re-read on the run; nothing is
    written. The run passes when the state is ``agree``
    or ``extracted`` and fails on any disagreement or
    on a record it could not read."""
    moment = now if now is not None else datetime.now(timezone.utc)
    sources = [_read_source(path) for path in source_paths]
    claims: list[dict] = []
    malformed: list[dict] = []
    claims_problem = ""
    if claims_path is not None:
        if not claims_path.is_file():
            claims_problem = (
                f"the claims path {claims_path} is not a file"
            )
        else:
            try:
                claims_text = claims_path.read_text(
                    encoding="utf-8-sig"
                )
            except (OSError, UnicodeDecodeError):
                claims_problem = (
                    f"the claims file {claims_path} cannot be "
                    "read as UTF-8 text"
                )
            else:
                claims, malformed = parse_claims(claims_text)
    section = compute_section(
        sources, claims, malformed, claims_problem, moment
    )
    counts = section["counts"]
    lines = [
        f"figures check over {counts['sources']} source "
        f"record(s) ({counts['figures']} figure(s) "
        f"extracted, {counts['claims']} claim(s) supplied, "
        f"{counts['disagreements']} disagreement(s))",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS"
        if section["state"] in ("agree", "extracted")
        else "FAIL"
    )
    fields = {
        "state": section["state"],
        "sources": counts["sources"],
        "figures": counts["figures"],
        "claims": counts["claims"],
        "disagreements": counts["disagreements"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def figures_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status figures-check``."""
    args = ctx.args
    sources = [
        str(source) for source in (getattr(args, "source", None) or [])
    ]
    if not sources:
        return _refusal(
            ctx,
            [
                "name the records: --source PATH, a source "
                "record file whose figures the run extracts "
                "(repeatable). A check over no sources would "
                "say nothing, so the check did not run."
            ],
            "no-sources",
        )
    claims_arg = str(getattr(args, "claims", "") or "")
    found, _section = run_figures_check(
        [Path(source).expanduser() for source in sources],
        Path(claims_arg).expanduser() if claims_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
