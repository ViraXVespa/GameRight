from __future__ import annotations
import re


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
