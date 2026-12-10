"""``gameright status cluster-report``: the Refactorer's
per-cluster report format, as data the tools emit and check.

The demo harness closed every cluster with the same report
(its BOT.md "After-cluster report"): the change, the bytes
before and after, the changelog, what still stood over the
floor, the next item, the rough edges. GameRight carried the
instruments but prescribed the format nowhere (harness audit
leg 2, absence 3); issue #274 then prescribed it in prose, in
the constitution the starter lays down (``protocol/
refactorer.md``, "The report"). This module is the format as
an enforceable thing (issue #276): the field list below is
the one source the emitted skeleton and the checker both
render from, so a cutter's report is produced in the format
rather than remembered in it.

Two modes, neither writes anything:

    emit (default)  print the report skeleton — the six
                    fields in the constitution's order, each
                    with its placeholder saying what it
                    carries. ``--job`` stamps a job id from
                    the tree's own constitution table into
                    the skeleton (an id the table does not
                    carry is refused in plain words; a tree
                    with no constitution is refused the same
                    way bot-status refuses — the format is
                    the constitution's).
    check           ``--check <file>`` validates a filled
                    report: every field present, in order,
                    and answered (an explicit "none" is an
                    answer; silence and a leftover template
                    placeholder are not); every Files-cut row
                    carrying a path and its bytes before and
                    after; the changelog path standing in the
                    tree; and — where the tree carries a
                    constitution — the job and next-job ids
                    standing in its table. Every problem is
                    named, all of them, in plain words: a
                    report that fails the format has not
                    closed its cluster. Without a constitution
                    the ids cannot be verified, and the
                    verdict says so (INFO at best) instead of
                    passing over an unverified reference.

What the checker does NOT do: re-measure the numbers. The
byte counts' provenance is the reporter's discipline (the
constitution: every number names the read that produced
it); the checker validates the format and the references it
can stand on — the ids against the tree's own table, the
changelog path against the tree.

One demo field does not carry: BOT.md's squash-merge
reminder. This house merges with merge commits, so the
reminder would prescribe a merge this repo does not make;
the constitution's six fields are the format here.

MCP classification (see ``gameright.core.mcp.ACCESS``): a
**read** — both modes only read and print.
"""
from __future__ import annotations

import re
from pathlib import Path

from gameright.core.found import Found, _missing_root, _root

from .botstatus import CONSTITUTION_REL, read_job_table

# The format as data: (key, heading, what the field carries),
# in the constitution's order. The skeleton the emitter prints
# and the sections the checker looks for both render from this
# one list, so the two can never disagree about the format.
REPORT_FIELDS: tuple[tuple[str, str, str], ...] = (
    (
        "change",
        "Change",
        "the change itself — its PR link or branch — and the job id",
    ),
    (
        "cuts",
        "Files cut",
        "every file the job cut: its path, and its bytes before and after",
    ),
    (
        "changelog",
        "Changelog",
        "the changelog entry's path — every change ships one, never omitted",
    ),
    (
        "standing",
        "Still over the floor",
        "what still stands over the floor or its budget, named — "
        "or that nothing does",
    ),
    (
        "next",
        "Next job",
        "the next job the punch list names — a job id, or none "
        "when no job has work standing",
    ),
    (
        "edges",
        "Rough edges",
        "anything the job found that it could not fix inside its "
        "scope — or none",
    ),
)

_PLACEHOLDER_RE = re.compile(r"<[^<>\n]+>")
_JOB_LINE_RE = re.compile(r"^job:\s*(\S+)\s*$", re.M)
_NEXT_LINE_RE = re.compile(r"^next:\s*(\S+)\s*$", re.M)
_CUT_ROW_RE = re.compile(r"^-\s+(.+?):\s*([\d,]+)\s*->\s*([\d,]+)\s*$")
_NONE_RE = re.compile(r"^\(?\s*none\b", re.I)


def render_template(job_id: str = "") -> list[str]:
    """The report skeleton: the six fields in order, each
    carrying its placeholder. The lines are the report file's
    starting shape — the cutter replaces every placeholder
    with the measured fact."""
    job = job_id or "<job id>"
    lines = [
        f"# Cluster report — {job}",
        "",
        "## Change",
        "change: <the PR link, or the branch>",
        f"job: {job}",
        "",
        "## Files cut",
        "- <path>: <bytes before> -> <bytes after>",
        "(or: none — <why the job cut no file>)",
        "",
        "## Changelog",
        "<the changelog entry's path>",
        "",
        "## Still over the floor",
        "<what still stands over the floor or its budget, named "
        "— or: nothing stands over the floor>",
        "",
        "## Next job",
        "next: <job id, or none>",
        "",
        "## Rough edges",
        "<anything the job found that it could not fix inside "
        "its scope — or: none>",
    ]
    return lines


def _sections(text: str) -> list[tuple[str, list[str]]]:
    """(heading, body lines) per ``## `` section, in file order."""
    sections: list[tuple[str, list[str]]] = []
    current: tuple[str, list[str]] | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = (line[3:].strip(), [])
            sections.append(current)
        elif current is not None:
            current[1].append(line)
    return sections


def _answered(body: list[str]) -> str:
    """A section's answer: its non-blank lines joined, or ""
    when the section carries nothing."""
    return "\n".join(line for line in body if line.strip()).strip()


def check_report(root: Path, report_path: Path) -> Found:
    """Validate one filled cluster report against the format
    and, where the tree carries a constitution, against the
    tree's own job table."""
    if not root.is_dir():
        return _missing_root(root, "a tree to check a cluster report against")
    if not report_path.is_file():
        return Found(
            lines=[
                f"Report not found: {report_path} is not a file. "
                "Nothing was checked. Pass --check with the filled "
                "report's path (the skeleton is this command's "
                "default output)."
            ],
            status="FAIL",
            fields={"error": "report-not-found", "report": str(report_path)},
        )
    try:
        text = report_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        detail = exc.strerror if isinstance(exc, OSError) and exc.strerror else str(exc)
        return Found(
            lines=[
                f"the report at {report_path} cannot be read: {detail}. "
                "Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "report-unreadable", "report": str(report_path)},
        )

    jobs, table_problem = read_job_table(root)
    table_ids = [job_id for job_id, _goal, _tools in jobs]
    sections = _sections(text)
    by_heading: dict[str, list[str]] = {}
    for heading, body in sections:
        by_heading.setdefault(heading, body)

    problems: list[str] = []
    present = 0
    # Presence and order: the report carries the format's
    # fields, in the format's order — the sameness is the
    # discipline, so a field out of order is named too.
    found_order = [heading for heading, _body in sections]
    expected = [heading for _key, heading, _c in REPORT_FIELDS]
    for key, heading, carries in REPORT_FIELDS:
        if heading not in by_heading:
            problems.append(
                f"the report carries no '{heading}' field — the "
                f"format's {key} field carries {carries}"
            )
        else:
            present += 1
    if present == len(REPORT_FIELDS):
        positions = [found_order.index(heading) for heading in expected]
        if positions != sorted(positions):
            problems.append(
                "the fields stand out of the format's order — the "
                "order is: " + ", ".join(expected)
            )

    bodies = {key: by_heading.get(heading, []) for key, heading, _c in REPORT_FIELDS}

    for key, heading, _carries in REPORT_FIELDS:
        if heading not in by_heading:
            continue
        body = bodies[key]
        answer = _answered(body)
        if not answer:
            problems.append(
                f"the '{heading}' field is empty — an explicit "
                "'none' is an answer; silence is not"
            )
            continue
        if _PLACEHOLDER_RE.search(answer):
            problems.append(
                f"the '{heading}' field still carries its template "
                "placeholder — replace every <...> with the measured fact"
            )

    job_id = ""
    change_answer = _answered(bodies["change"]) if "Change" in by_heading else ""
    if change_answer and not _PLACEHOLDER_RE.search(change_answer):
        match = _JOB_LINE_RE.search(change_answer)
        if not match:
            problems.append(
                "the 'Change' field names no job id — a 'job: <id>' "
                "line, the id from the constitution's job table"
            )
        else:
            job_id = match.group(1)
            if table_ids and job_id not in table_ids:
                problems.append(
                    f"the job id it names, {job_id}, does not stand in "
                    f"this tree's job table ({', '.join(table_ids)})"
                )

    cuts = 0
    bytes_before = 0
    bytes_after = 0
    if "Files cut" in by_heading:
        for line in bodies["cuts"]:
            if not line.strip():
                continue
            row = _CUT_ROW_RE.match(line.strip())
            if row:
                cuts += 1
                bytes_before += int(row.group(2).replace(",", ""))
                bytes_after += int(row.group(3).replace(",", ""))
            elif _NONE_RE.match(line.strip()):
                continue
            elif _PLACEHOLDER_RE.search(line):
                continue  # already named by the placeholder pass
            else:
                problems.append(
                    "this 'Files cut' line carries no path and bytes: "
                    f"'{line.strip()}' — one row per file, '- <path>: "
                    "<bytes before> -> <bytes after>', or an explicit none"
                )

    changelog_rel = ""
    if "Changelog" in by_heading:
        answer = _answered(bodies["changelog"])
        if answer and not _PLACEHOLDER_RE.search(answer):
            changelog_rel = answer.splitlines()[0].strip().strip("`").strip()
            if not (root / changelog_rel).is_file():
                problems.append(
                    f"the changelog path it names, {changelog_rel}, "
                    "does not stand in this tree"
                )

    next_id = ""
    if "Next job" in by_heading:
        answer = _answered(bodies["next"])
        if answer and not _PLACEHOLDER_RE.search(answer):
            match = _NEXT_LINE_RE.search(answer)
            if not match:
                problems.append(
                    "the 'Next job' field names no next job — a "
                    "'next: <id>' line, or 'next: none'"
                )
            else:
                next_id = match.group(1)
                if table_ids and next_id != "none" and next_id not in table_ids:
                    problems.append(
                        f"the next job it names, {next_id}, does not "
                        f"stand in this tree's job table "
                        f"({', '.join(table_ids)})"
                    )

    verified = bool(table_ids)
    lines = [f"cluster-report check: {report_path}"]
    if problems:
        lines.extend(f"- {problem}" for problem in problems)
        status = "FAIL"
    elif not verified:
        lines.append(
            f"the format holds, but this tree carries no usable job "
            f"table ({table_problem}) — the job ids stand unverified"
        )
        status = "INFO"
    else:
        lines.append(
            f"the report carries the format: job {job_id}, {cuts} "
            f"file(s) cut ({bytes_before} -> {bytes_after} bytes), "
            f"changelog {changelog_rel}, next {next_id or 'none'}"
        )
        status = "PASS"
    fields = {
        "report": str(report_path),
        "fields": len(REPORT_FIELDS),
        "present": present,
        "problems": len(problems),
        "job": job_id,
        "next": next_id,
        "cuts": cuts,
        "bytes_before": bytes_before,
        "bytes_after": bytes_after,
        "changelog": changelog_rel,
        "verified": verified,
    }
    return Found(lines=lines, status=status, fields=fields)


def emit_template(root: Path, job_id: str = "") -> Found:
    """The skeleton for one tree: the format, with ``job_id``
    stamped in when given — validated against the tree's own
    table first, in bot-status's refusal discipline."""
    if not root.is_dir():
        return _missing_root(root, "a tree to emit a cluster report for")
    jobs, problem = read_job_table(root)
    if problem:
        return Found(
            lines=[
                "the cluster report format is the constitution's, and "
                f"this tree's cannot be read: {problem}"
            ],
            status="FAIL",
            fields={"error": "job-table-unusable", "jobs": 0},
        )
    if job_id:
        table_ids = [j for j, _g, _t in jobs]
        if job_id not in table_ids:
            return Found(
                lines=[
                    f"job {job_id} does not stand in this tree's job "
                    f"table ({', '.join(table_ids)}) — the report's "
                    "Change field names a job the constitution "
                    "charters, so the skeleton is not stamped with "
                    "one it does not."
                ],
                status="FAIL",
                fields={"error": "unknown-job", "job": job_id},
            )
    return Found(
        lines=render_template(job_id),
        status="INFO",
        fields={"template": True, "job": job_id, "constitution": CONSTITUTION_REL},
    )


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def cluster_report_cmd(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    check = getattr(ctx.args, "check", None)
    if check:
        return _emit(ctx, check_report(root, Path(str(check)).expanduser()))
    return _emit(ctx, emit_template(root, job_id=str(getattr(ctx.args, "job", "") or "")))
