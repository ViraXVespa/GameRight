from __future__ import annotations
from pathlib import Path
from ..ciworkflow import NO_JOB_SURFACES, SURFACE_ORDER
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)


WORKFLOWS_REL = ".github/workflows"


# The check surfaces that carry a CI job — the vocabulary
# the coverage read compares a declaration against. deps
# is detected by setup ci but deliberately given no job
# (ciworkflow.NO_JOB_SURFACES), so it can never stand in
# a workflow's jobs: and never in the uncovered set.
JOB_SURFACES = tuple(
    key for key in SURFACE_ORDER if key not in NO_JOB_SURFACES
)


def _workflow_jobs(text: str) -> tuple[list[str], str]:
    """(job names, problem) for one workflow file's text:
    the keys under the top-level ``jobs:`` section, in
    file order. The read is a line scan in the subset
    spirit — a workflow is the repo's own file, in its
    own idiom, and the scan takes only what the shape
    plainly gives: the first indent level under ``jobs:``
    is the job level, deeper lines are job bodies, and
    the section ends at the next top-level key. A line
    at the job level that is not a job entry, or a file
    with no ``jobs:`` section at all, is a problem in
    plain words and no job names are taken from the
    file — a drifted shape is named, never guessed at."""
    jobs: list[str] = []
    in_jobs = False
    job_indent: int | None = None
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        if not in_jobs:
            if indent != 0:
                continue
            key, sep, value = stripped.partition(":")
            if not sep or _yaml_scalar(key) != "jobs":
                continue
            if value.strip() == "{}":
                return [], ""
            if value.strip():
                return [], (
                    "its jobs: section does not stand as a "
                    "mapping of job name to job"
                )
            in_jobs = True
            continue
        if indent == 0:
            break
        if job_indent is None:
            job_indent = indent
        if indent < job_indent:
            break
        if indent > job_indent:
            continue
        key, sep, _value = stripped.partition(":")
        if not sep or stripped.startswith("- "):
            return [], (
                f"the line {stripped!r} stands under jobs: "
                "but is not a job entry"
            )
        jobs.append(str(_yaml_scalar(key)))
    if not in_jobs:
        return [], "the file declares no jobs: section"
    return jobs, ""


def read_ci_checks(root: Path) -> dict:
    """The coverage read's CI half for one tree:
    {state, checks, unread, files}. ``checks`` is the
    harness check jobs the tree's workflow files carry
    — job names among JOB_SURFACES, in surface order,
    however the repo wired them (the generated checks
    workflow or its own). ``unread`` names each workflow
    file the read could not take, with its problem;
    state is ``read`` (every workflow file read),
    ``partial`` (some read, some named unread — the
    checks are a floor, not the whole set), ``unread``
    (workflow files stand but none could be read) or
    ``absent`` (no workflow files stand). The read
    never guesses: a file it cannot take contributes
    its name and problem, not an invented job set."""
    folder = root / WORKFLOWS_REL
    files: list[Path] = []
    if folder.is_dir():
        files = sorted(
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix in (".yml", ".yaml")
        )
    if not files:
        return {"state": "absent", "checks": [], "unread": [], "files": 0}
    found: set[str] = set()
    unread: list[dict] = []
    for path in files:
        rel = f"{WORKFLOWS_REL}/{path.name}"
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            unread.append(
                {"file": rel, "problem": "the file cannot be read as UTF-8 text"}
            )
            continue
        jobs, problem = _workflow_jobs(text)
        if problem:
            unread.append({"file": rel, "problem": problem})
            continue
        found.update(job for job in jobs if job in JOB_SURFACES)
    checks = [key for key in JOB_SURFACES if key in found]
    if not unread:
        state = "read"
    elif len(unread) < len(files):
        state = "partial"
    else:
        state = "unread"
    return {
        "state": state,
        "checks": checks,
        "unread": unread,
        "files": len(files),
    }


def _coverage_lines(coverage: dict, uncovered: list[str]) -> list[str]:
    """The verdict's coverage lines: the uncovered set
    by name, or the empty set said so, or the read's
    own failure named — never silence over a universe
    the read did not examine."""
    state = coverage["state"]
    if state == "absent":
        return [
            f"coverage: no CI workflow stands under "
            f"{WORKFLOWS_REL}/, so the checks CI runs could "
            "not be read — the declaration's coverage of "
            "CI is unexamined on this run, and the verdict "
            "above covers the declared set alone"
        ]
    lines: list[str] = []
    for item in coverage["unread"]:
        lines.append(
            f"coverage: {item['file']} could not be read "
            f"({item['problem']}), so the checks it carries "
            "are unknown — nothing is guessed from it"
        )
    if state == "unread":
        lines.append(
            "coverage: no workflow file could be read, so "
            "the set of checks CI runs is unknown and the "
            "declaration's coverage of CI is unexamined on "
            "this run"
        )
        return lines
    read_word = (
        f"read from {coverage['files']} workflow file(s) "
        f"under {WORKFLOWS_REL}/"
    )
    if state == "partial":
        read_word += (
            f" ({len(coverage['unread'])} named unread above, "
            "so the set read is a floor, not the whole)"
        )
    if uncovered:
        names = ", ".join(uncovered)
        pronoun = "it" if len(uncovered) == 1 else "them"
        lines.append(
            f"coverage: uncovered — CI runs {names}, and "
            f"the declaration neither declares {pronoun} "
            f"nor names {pronoun} direct. A check may run "
            "outside the gate deliberately, but it is named "
            "somewhere: declared under checks:, listed "
            "under direct:, or printed here"
        )
    else:
        lines.append(
            f"coverage: every check CI runs is declared "
            f"or named direct — {len(coverage['checks'])} "
            f"CI check(s) {read_word}, and the uncovered "
            "set is empty"
        )
    return lines
