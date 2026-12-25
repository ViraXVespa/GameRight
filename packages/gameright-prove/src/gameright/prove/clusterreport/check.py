from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, _root
from ..botstatus import CONSTITUTION_REL, read_job_table
from .patterns import REPORT_FIELDS, _CUT_ROW_RE, _JOB_LINE_RE, _NEXT_LINE_RE, _NONE_RE, _PLACEHOLDER_RE, _answered, _sections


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
