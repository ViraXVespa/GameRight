"""The dated-entry append: ``gameright status
record-append`` (issue #1049).

Every agent desk keeps dated record files — intake
logs, session notes, memory files — and the filing
mechanics are identical everywhere: take the entry's
text, stamp it, append it in the file's standing
format, index it. This command is those mechanics
as a tool. The per-desk file format is configuration,
not code; the judgment around an entry (what earns
one, how it is tagged, what it conflicts with) stays
with the agent — the tool files what it is handed,
exactly as handed, and reports what it appended.

**The denomination.** An entry is its ``--title``
under the calendar date of its ``--at`` timestamp
(an ISO 8601 instant; the date is read in the
timestamp's own offset, as written; no ``--at``
stands on the current UTC instant). That pair —
date and title — is the entry's whole identity,
derived from the inputs on every run; no ledger is
kept, so a re-run of the same entry appends nothing
and says so.

The block is the heading rendered from the format's
``heading`` template, a blank line, and the entry
text. Blocks are separated by exactly one blank
line and the file ends in exactly one newline. A
block stands when its heading line stands in the
file; a standing block is never rewritten, even
when the handed text has moved on — append-only
means the first writing stands. Blocks append at
the end of the record file, except under an in-file
index, where they append immediately before the
index heading: entries above, index last.

The index line is rendered from the ``index_line``
template. The index is a separate file (``index_file``,
relative to the record file's directory; the default
is ``INDEX.md`` beside it) whose lines append at its
end, or a section of the record file itself, under
``index_heading``, whose lines append at the
section's end. A line in the index region belongs
to the entry when it carries both the entry's date
and its title: byte-equal to the rendered line, it
stands; different, it is refreshed in place, at its
own position; absent, the line is appended. On a
change a file is rewritten from its lines, existing
lines byte-identical — only the appended or
refreshed line and the final newline are the run's.

**The format is configuration** (``--config``, a
TOML file): ``heading`` and ``index_line`` templates
— each naming ``{date}`` and ``{title}``, either
naming ``{timestamp}``, no other placeholder — and
at most one of ``index_file`` / ``index_heading``.
No config, or a config naming neither placement,
stands on the defaults above. The format half —
the config's reading, the rendering, the byte form
— lives in ``statusrecordform.py``. A target whose
standing form the configuration cannot match is
refused in plain words, its bytes untouched: a
record or index file carrying CRLF line endings, an
in-file index whose heading a non-empty record file
does not carry, a template or config defect, an
empty or multi-line title, an empty entry, an
unparseable timestamp, a missing parent directory.
A missing record or index file is created.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from . import statusrecordform as form
from .statusrecordform import Refusal


def _append_block(lines: list[str], block: list[str], before: int | None) -> list[str]:
    """The block at its standing position, one blank line around it."""
    at = len(lines) if before is None else before
    out = list(lines)
    chunk = list(block)
    if at > 0 and out[at - 1] != "":
        chunk = [""] + chunk
    if before is not None:
        chunk = chunk + [""]
    return out[:at] + chunk + out[at:]


def _index_region(lines: list[str], heading: str) -> tuple[int, int]:
    """The in-file index lines' span: under the heading, to the next one."""
    start = lines.index(heading) + 1
    end = start
    while end < len(lines) and not lines[end].startswith("#"):
        end += 1
    return start, end


def _place_index(
    lines: list[str], region: tuple[int, int], date: str, title: str, rendered: str
) -> tuple[list[str], str]:
    """The entry's index line standing: appended, refreshed, or standing."""
    start, end = region
    for at in range(start, end):
        if date in lines[at] and title in lines[at]:
            if lines[at] == rendered:
                return lines, "standing"
            out = list(lines)
            out[at] = rendered
            return out, "refreshed"
    out = list(lines)
    out.insert(end, rendered)
    return out, "appended"


def record_append(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status record-append``."""
    try:
        return _run(ctx)
    except Refusal as refusal:
        ctx.out.line(f"Record append refused: {refusal.message}")
        return "FAIL", {"state": "refused", "error": refusal.slug}


def _run(ctx) -> tuple[str, dict]:
    args = ctx.args
    if not str(getattr(args, "file", "") or ""):
        raise Refusal("no-file", "no record file is named — pass --file PATH")
    record_path = Path(str(args.file))
    title = str(getattr(args, "title", "") or "").strip()
    if not title or "\n" in title:
        raise Refusal("bad-title", "the entry's title is empty or carries a line break")
    entry = getattr(args, "entry", None)
    entry_file = getattr(args, "entry_file", None)
    if bool(entry) == bool(entry_file):
        raise Refusal(
            "entry-source",
            "name the entry's text exactly once: --entry TEXT or --entry-file PATH",
        )
    if entry_file:
        try:
            text = Path(str(entry_file)).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise Refusal("unreadable", f"the entry file {entry_file} does not read: {exc}")
    else:
        text = str(entry)
    body = form.entry_lines(text)
    raw_at = str(getattr(args, "at", "") or "") or datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")
    date, stamp = form.entry_date(raw_at)
    fmt = form.load_format(str(getattr(args, "config", "") or ""))
    heading = form.render(fmt["heading"], date, title, stamp)
    index_line = form.render(fmt["index_line"], date, title, stamp)
    block = [heading, "", *body]

    if not record_path.parent.is_dir():
        raise Refusal(
            "missing-parent",
            f"the record file's directory {record_path.parent} does not stand; "
            "the tool creates files, not directories",
        )
    record_lines = form.read_lines(record_path)
    record_created = record_lines is None
    record_lines = record_lines or []
    block_state = "standing" if heading in record_lines else "appended"
    index_created = False

    if fmt["index_heading"] is not None:
        index_heading = fmt["index_heading"]
        if record_lines and index_heading not in record_lines:
            raise Refusal(
                "index-heading-absent",
                f"the record file does not carry the format's index heading "
                f"{index_heading!r}; the tool does not guess where its index stands",
            )
        if block_state == "appended":
            before = (
                record_lines.index(index_heading)
                if index_heading in record_lines
                else None
            )
            record_lines = _append_block(record_lines, block, before)
        if index_heading not in record_lines:
            record_lines = record_lines + [index_heading]
        region = _index_region(record_lines, index_heading)
        record_lines, index_state = _place_index(
            record_lines, region, date, title, index_line
        )
        if block_state == "appended" or index_state != "standing" or record_created:
            form.write_lines(record_path, record_lines)
        index_where = "in-file"
    else:
        index_path = record_path.parent / (fmt["index_file"] or form.DEFAULT_INDEX_FILE)
        index_lines = form.read_lines(index_path)
        index_created = index_lines is None
        index_lines = index_lines or []
        if block_state == "appended":
            record_lines = _append_block(record_lines, block, None)
            form.write_lines(record_path, record_lines)
        index_lines, index_state = _place_index(
            index_lines, (0, len(index_lines)), date, title, index_line
        )
        if index_state != "standing" or index_created:
            form.write_lines(index_path, index_lines)
        index_where = str(index_path)

    ctx.out.line(f"block: {block_state} — {heading}")
    ctx.out.line(f"index: {index_state} — {index_line} ({index_where})")
    created = (
        "record+index"
        if record_created and index_created
        else "record"
        if record_created
        else "index"
        if index_created
        else "none"
    )
    return "PASS", {
        "file": str(record_path),
        "date": date,
        "block": block_state,
        "index": index_state,
        "created": created,
    }
