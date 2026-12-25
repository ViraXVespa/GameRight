"""Declared deviations for a tree's generated CI workflows (issue #846).

``gameright setup ci --check`` is the drift read over the
generated workflows: it compares the installed files
against a fresh generation. The generated header promises
"Generated once, owned thereafter — edit freely," but the
read's projection of *correct* was the undeviated render
alone, so a consumer whose deviations stand on the
record — WhatDwellsBelow #157: two generated jobs
removed, deliberately — got a permanently meaningless
read: the check always reported drift, so it reported
nothing, and the consumer hand-wrapped the shipped check
with a local script standing between it and the tree.

Beside the deviations, the same file carries the tree's
**remainder records** (issue #1734): the hand-owned
workflows that stand outside the generated set and
interact with it — a workflow carrying an exception to
the generated form's discipline in its own header, a
hand-kept scheduled form of a generated judgement, two
judgements under near-identical names in the tree's two
workflow sets, the workflows whose triggers are events
the checks workflow never fires on (pushes to the
default branch, closed pull requests, schedules). One
entry per workflow:

    [[remainder]]
    file = ".github/workflows/nightly.yml"
    kind = "nightly form"
    reason = "the checks workflow's jobs in scheduled
    full form, kept in sync by hand"

``file`` is the workflow's path in the tree; ``kind`` is
the remainder's class in the tree's own words; ``reason``
is what stands there and why, likewise. The drift read
judges a remainder the way it judges a declaration: the
named file must stand in the tree, the records in effect
are named on a passing read, and a record whose file has
gone is a named stale finding — the register and the
files agree, or the read says where they do not. A
remainder records a workflow the generator does not
manage, so it never enters the render: it is the
register's account of the hand-owned remainder, not an
instruction to generation.

The declaration is the fix, in the neighbouring form of
the tree's other harness declarations: the consumer
records its deviations in ``design/ci-deviations.toml``
(authored data in ``design/``, the doc drift guard's
``design/drift.toml`` dialect), one entry per deviation:

    [[deviation]]
    job = "floor-check"
    action = "removed"
    reason = "the floor check runs in this tree's own
    workflow, beside the toolchain it floors"

``job`` is the generated job's key; ``action`` is
``removed`` (the render emits the job, the installed file
does not carry it) or ``added`` (the installed file
carries a job the render does not emit); ``reason`` is
what deviates and why, in the consumer's own words;
``file`` names the generated workflow the deviation
stands in and defaults to the checks workflow. Every
entry names one job, one action, and its reason — a
blanket ignore is not expressible in the shape, because
an unnamed deviation is exactly the silent loss this
mechanism exists to end.

The check judges each workflow against the render *as
deviated*: the fresh render's job blocks, minus the
declared-removed jobs, against the installed file's job
blocks, minus the declared-added jobs — block for block,
the blank lines between blocks unjudged (they are
separators, not content). Drift is what differs from the
declared state, not from the undeviated render, and
where the comparison still fails the read names the jobs
the difference stands in, where the block split
localizes it. Declarations in effect are named on the
passing read, with their reasons.

A declaration that stops matching its record is itself a
named finding, and the read fails on it — declarations
rot visibly, never silently:

- a ``removed`` job the fresh render no longer emits
  (the surface that earned it left the tree);
- a ``removed`` job that stands in the installed file
  (the declared deviation is not in effect);
- an ``added`` job the render now emits (the generator
  took the job over; the declaration's premise died);
- an ``added`` job absent from the installed file;
- a declaration naming a generated file that does not
  stand under the tree.

A declaration file that stands but cannot be read — an
unparseable file, an entry missing its job, action or
reason, an unknown action, file or key, a duplicate
entry for one job — is a problem in plain words, and the
check refuses on it: a broken declaration is reported,
never silently defaulted past, the rule every
``setup ci`` declaration read keeps.

The block machinery reads the generator's own text shape
(core emits the workflows as text and parses no YAML):
the head is everything through the ``jobs:`` line; each
job's block runs from its key line to the next entry at
the jobs indent, and the comment blocks standing where
no job stands are entries of their own.

The render side stands here too (issue #1412): the
workflows regeneration — the path ``setup verify``, the
commit-time hook and the merge resolver all dispatch —
holds a tree to the render *as deviated*, the fresh
generation with its declared deviations applied, and
writes that render rather than the undeviated pair: a
declared-removed job is absent from what regeneration
writes (restoring it silently was the loss this
mechanism exists to end), and a declared-added job's
block is carried over from the installed file, standing
after the generated jobs in the order the file carries
them. A declaration whose premise has died — a removed
job the render no longer emits, an added job the render
now emits, an added job the installed file does not
carry for the render to preserve — fails the
regeneration in the same named stale form the drift
read uses, before anything is written.
"""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from .doclayout import tree_path

DECLARATIONS_REL = "design/ci-deviations.toml"
WORKFLOW_REL = ".github/workflows/gameright.yml"
SWEEP_WORKFLOW_REL = ".github/workflows/gameright-pr-sweep.yml"
WORKFLOW_RELS = (WORKFLOW_REL, SWEEP_WORKFLOW_REL)
DEFAULT_FILE = WORKFLOW_REL
ACTIONS = ("removed", "added")
_ENTRY_KEYS = {"job", "action", "reason", "file"}

_JOB_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_ENTRY_START_RE = re.compile(r"^  \S")
_JOB_LINE_RE = re.compile(r"^  ([A-Za-z0-9][A-Za-z0-9_-]*):(\s*(#.*)?)$")


@dataclass(frozen=True)
class Deviation:
    """One declared deviation: a job, its action, its reason.

    ``file`` is the generated workflow the deviation
    stands in (one of WORKFLOW_RELS); ``reason`` is the
    consumer's own words for what deviates and why — the
    declaration is not a declaration without it.
    """

    job: str
    action: str
    reason: str
    file: str = DEFAULT_FILE

    def describe(self) -> str:
        """The declaration in one line, for the read's face."""
        return f"job {self.job} {self.action} in {self.file} — {self.reason}"


def read_deviations(root: Path) -> tuple[list[Deviation], list[str]]:
    """(deviations, problems) for a tree's declaration file.

    A tree with no declaration file declares no
    deviations. A file that stands but cannot be read —
    unparseable, an entry in a shape the declaration does
    not carry, an entry missing its job, action or
    reason, a duplicate entry for one job in one file —
    yields problems in plain words and no deviations:
    the check refuses on the record it cannot read
    rather than judging against half of it.
    """
    path = tree_path(root, DECLARATIONS_REL)
    if not path.is_file():
        return [], []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        return [], [
            f"{DECLARATIONS_REL} could not be read as a "
            f"deviation declaration ({exc}), so the "
            "deviations it records cannot be told from it."
        ]
    problems: list[str] = []
    for key in data:
        if key not in ("deviation", "remainder"):
            problems.append(
                f"{DECLARATIONS_REL} carries a top-level "
                f"{key!r} entry; the declaration's shape is "
                "[[deviation]] and [[remainder]] entries "
                "and nothing else, so the record cannot be "
                "read as written."
            )
    entries = data.get("deviation", [])
    if not isinstance(entries, list):
        problems.append(
            f"{DECLARATIONS_REL} declares its deviations in "
            "a shape the declaration does not carry "
            "(deviation is not a list of tables), so the "
            "deviations it records cannot be told from it."
        )
        entries = []
    deviations: list[Deviation] = []
    seen: set[tuple[str, str]] = set()
    for index, entry in enumerate(entries, start=1):
        where = f"{DECLARATIONS_REL} entry {index}"
        if not isinstance(entry, dict):
            problems.append(
                f"{where} is not a table, so the deviation "
                "it means to record cannot be told from it."
            )
            continue
        for key in entry:
            if key not in _ENTRY_KEYS:
                problems.append(
                    f"{where} carries a {key!r} key the "
                    "declaration's shape does not carry "
                    "(job, action, reason and file are its "
                    "keys), so the record cannot be read "
                    "as written."
                )
        job = entry.get("job")
        if not isinstance(job, str) or not _JOB_KEY_RE.match(job.strip()):
            problems.append(
                f"{where} names no job the declaration can "
                f"carry (job is {job!r}; write the generated "
                "job's key, as it stands in the workflow)."
            )
            continue
        action = entry.get("action")
        if action not in ACTIONS:
            problems.append(
                f"{where} (job {job.strip()}) declares "
                f"action {action!r}; the declaration's "
                "actions are 'removed' and 'added', so the "
                "deviation it means to record cannot be "
                "told from it."
            )
            continue
        reason = entry.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            problems.append(
                f"{where} (job {job.strip()}) records no "
                "reason; a declaration names what deviates "
                "and why, so an entry without its reason "
                "is not a declaration."
            )
            continue
        file = entry.get("file", DEFAULT_FILE)
        if file not in WORKFLOW_RELS:
            problems.append(
                f"{where} (job {job.strip()}) names file "
                f"{file!r}; a deviation stands in one of "
                "the generated workflows ("
                + ", ".join(WORKFLOW_RELS)
                + "), so the record cannot be read as written."
            )
            continue
        key = (file, job.strip())
        if key in seen:
            problems.append(
                f"{where} declares job {job.strip()} in "
                f"{file} a second time; one job carries one "
                "declaration, so the record contradicts "
                "itself."
            )
            continue
        seen.add(key)
        deviations.append(
            Deviation(
                job=job.strip(),
                action=action,
                reason=" ".join(reason.split()),
                file=file,
            )
        )
    if problems:
        return [], problems
    return deviations, []


@dataclass
class _Entry:
    """One entry in a workflow's jobs section: a job's
    block (``key`` set), or a standing text block — the
    comment blocks that stand where no job stands, and
    anything else at the jobs indent. ``lines`` carries
    the block's content with its trailing blank
    separators stripped: the blanks between blocks are
    separators, not content, and the comparison does not
    judge them."""

    key: str | None
    lines: list[str] = field(default_factory=list)


def _split_workflow(text: str) -> tuple[list[str], list[_Entry]] | None:
    """(head, entries) for a workflow text, or None when
    the text carries no readable jobs section.

    The head is every line through the ``jobs:`` line.
    Each entry begins at a line indented exactly to the
    jobs level and runs to the next such line: a job
    entry from its key line, a text entry from whatever
    stands at that indent (in the generator's shape, a
    comment block).
    """
    lines = text.split("\n")
    try:
        jobs_at = lines.index("jobs:")
    except ValueError:
        return None
    head = lines[: jobs_at + 1]
    entries: list[_Entry] = []
    current: _Entry | None = None
    for line in lines[jobs_at + 1 :]:
        if _ENTRY_START_RE.match(line):
            match = _JOB_LINE_RE.match(line)
            current = _Entry(
                key=match.group(1) if match else None, lines=[line]
            )
            entries.append(current)
            continue
        if current is None:
            current = _Entry(key=None, lines=[])
            entries.append(current)
        current.lines.append(line)
    for entry in entries:
        while entry.lines and not entry.lines[-1].strip():
            entry.lines.pop()
    return head, entries


def _job_entries(entries: list[_Entry]) -> dict[str, _Entry]:
    """Job key -> its entry, for a split workflow."""
    return {entry.key: entry for entry in entries if entry.key is not None}


@dataclass
class FileJudgement:
    """One workflow file's judgement against its declared
    deviations: the lines for the read's face, whether the
    file stands as declared, and the declarations that
    stood in effect on it."""

    status: str  # "PASS" or "FAIL"
    error: str | None  # None, or a "*-stale"/"*-unreadable" word
    lines: list[str]
    in_effect: list[Deviation]


def judge_workflow(
    rel: str,
    fresh: str,
    existing: str,
    deviations: list[Deviation],
    version: str,
) -> FileJudgement:
    """Judge one installed workflow against its render as deviated.

    ``deviations`` are the declarations naming this file.
    The judgement is the deviated block comparison plus
    the standing of each declaration: a declaration whose
    deviation no longer stands is a stale finding and
    fails the read even where the blocks agree, because a
    record that no longer matches the tree is itself the
    drift the declaration exists to prevent.
    """
    fresh_split = _split_workflow(fresh)
    existing_split = _split_workflow(existing)
    if fresh_split is None or existing_split is None:
        which = (
            "a fresh generation"
            if fresh_split is None
            else "the installed file"
        )
        return FileJudgement(
            status="FAIL",
            error="deviation-unreadable",
            lines=[
                f"{rel} carries declared deviations in "
                f"{DECLARATIONS_REL}, but {which} has no "
                "readable jobs section, so the deviations "
                "cannot be checked against it.",
                "Restore the workflow's generated shape, "
                "or remove the declarations it cannot be "
                "read against. Nothing was written.",
            ],
            in_effect=[],
        )
    fresh_head, fresh_entries = fresh_split
    existing_head, existing_entries = existing_split
    render_jobs = _job_entries(fresh_entries)
    standing_jobs = _job_entries(existing_entries)

    stale: list[str] = []
    in_effect: list[Deviation] = []
    for deviation in deviations:
        if deviation.action == "removed":
            if deviation.job not in render_jobs:
                stale.append(
                    f"declared deviation no longer stands: "
                    f"{deviation.describe()} — a fresh "
                    "generation carries no such job, so "
                    "there is nothing left to remove. "
                    "Remove the declaration from "
                    f"{DECLARATIONS_REL}, or restore the "
                    "surface that earns the job."
                )
            elif deviation.job in standing_jobs:
                stale.append(
                    f"declared deviation not in effect: "
                    f"{deviation.describe()} — the job "
                    "stands in the installed file, so the "
                    "deviation the declaration records is "
                    "not the file's state. Remove the job "
                    "from the file, or remove the "
                    "declaration."
                )
            else:
                in_effect.append(deviation)
        else:  # added
            if deviation.job in render_jobs:
                stale.append(
                    f"declared deviation no longer stands: "
                    f"{deviation.describe()} — a fresh "
                    "generation now emits that job, so the "
                    "declaration's premise is gone. Remove "
                    f"the declaration from {DECLARATIONS_REL}."
                )
            elif deviation.job not in standing_jobs:
                stale.append(
                    f"declared deviation not in effect: "
                    f"{deviation.describe()} — the "
                    "installed file carries no such job, "
                    "so the deviation the declaration "
                    "records is not the file's state. Add "
                    "the job to the file, or remove the "
                    "declaration."
                )
            else:
                in_effect.append(deviation)

    removed = {d.job for d in in_effect if d.action == "removed"}
    added = {d.job for d in in_effect if d.action == "added"}
    expected = [
        entry for entry in fresh_entries if entry.key not in removed
    ]
    actual = [
        entry for entry in existing_entries if entry.key not in added
    ]
    drift_lines: list[str] = []
    if fresh_head != existing_head or expected != actual:
        places: list[str] = []
        if fresh_head != existing_head:
            places.append("the text before its jobs")
        expected_jobs = {
            entry.key: entry.lines
            for entry in expected
            if entry.key is not None
        }
        actual_jobs = {
            entry.key: entry.lines
            for entry in actual
            if entry.key is not None
        }
        for key in sorted(set(expected_jobs) | set(actual_jobs)):
            if expected_jobs.get(key) != actual_jobs.get(key):
                places.append(f"job {key}")
        expected_text = [
            entry.lines for entry in expected if entry.key is None
        ]
        actual_text = [
            entry.lines for entry in actual if entry.key is None
        ]
        if expected_text != actual_text:
            places.append("the comment text between its jobs")
        drift_lines.append(
            f"{rel} differs from what this tree and "
            f"gameright {version} would generate"
            + (
                ", as deviated by the tree's declared "
                "deviations"
                if in_effect
                else ""
            )
            + ": the tree's check surfaces or the "
            "generating version have moved since it was "
            "written, or it was edited by hand beyond "
            "what the declarations record."
        )
        if places:
            drift_lines.append(
                "The difference stands in: "
                + ", ".join(places)
                + "."
            )
        drift_lines.append(
            "Hand edits are yours to keep — the file is "
            "owned once generated. To regenerate instead, "
            "run `gameright setup ci --force`; to own an "
            f"edit as a deviation, declare it in "
            f"{DECLARATIONS_REL}. Nothing was written."
        )

    lines = stale + drift_lines
    if lines:
        error = "deviation-stale" if stale else "workflow-stale"
        return FileJudgement(
            status="FAIL", error=error, lines=lines, in_effect=in_effect
        )
    lines = [
        f"{rel} is what this tree and gameright {version} "
        "would generate, as deviated by the tree's "
        "declared deviations:"
    ]
    lines += [
        f"  declared: {deviation.describe()}"
        for deviation in in_effect
    ]
    return FileJudgement(
        status="PASS", error=None, lines=lines, in_effect=in_effect
    )


def _split_segments(
    text: str,
) -> tuple[list[str], list[tuple[str | None, list[str]]]] | None:
    """(head, segments) for a workflow text, or None when
    the text carries no readable jobs section — the
    render-side split.

    A segment is one entry at the jobs indent (a job's
    block, or a standing text block) *with* the blank
    separator lines that follow it, exactly as they
    stand: where the judgement's split strips the
    separators as unjudged, the render must put them
    back byte for byte, so the composition below is
    built from segments, not from the judged entries.
    """
    lines = text.split("\n")
    try:
        jobs_at = lines.index("jobs:")
    except ValueError:
        return None
    head = lines[: jobs_at + 1]
    segments: list[tuple[str | None, list[str]]] = []
    current: tuple[str | None, list[str]] | None = None
    for line in lines[jobs_at + 1 :]:
        if _ENTRY_START_RE.match(line):
            match = _JOB_LINE_RE.match(line)
            current = (match.group(1) if match else None, [line])
            segments.append(current)
            continue
        if current is None:
            current = (None, [])
            segments.append(current)
        current[1].append(line)
    return head, segments


def deviated_render(
    rel: str,
    fresh: str,
    existing: str | None,
    deviations: list[Deviation],
) -> tuple[str | None, list[str]]:
    """(text, stale lines) for one workflow's render as deviated.

    The fresh generation with the file's declared
    deviations applied: declared-removed jobs are absent,
    and declared-added jobs' blocks are carried over from
    the installed file (``existing``), standing after the
    generated entries in the order the file carries them.
    The head is the fresh generation's, so the render a
    deviated tree is held to moves with the generator
    exactly as the undeviated one does.

    A declaration whose premise has died yields no text
    and the stale findings in the drift read's own named
    forms, so a regeneration refuses on it before writing
    anything: a removed job the fresh render no longer
    emits, an added job the render now emits, or an added
    job the installed file does not carry (there is no
    block for the render to preserve, and inventing one
    would put words in the consumer's file). A removed
    job standing in the installed file is *not* stale
    here: writing the deviated render is the act that
    removes it, which is the regeneration's office.
    """
    fresh_split = _split_segments(fresh)
    existing_split = (
        _split_segments(existing) if existing is not None else None
    )
    if fresh_split is None or (
        existing is not None and existing_split is None
    ):
        which = (
            "a fresh generation"
            if fresh_split is None
            else "the installed file"
        )
        return None, [
            f"{rel} carries declared deviations in "
            f"{DECLARATIONS_REL}, but {which} has no "
            "readable jobs section, so the deviations "
            "cannot be applied to it.",
            "Restore the workflow's generated shape, "
            "or remove the declarations it cannot be "
            "read against. Nothing was written.",
        ]
    fresh_head, fresh_segments = fresh_split
    existing_segments = existing_split[1] if existing_split else []
    render_jobs = {
        key: lines for key, lines in fresh_segments if key is not None
    }
    standing_jobs = {
        key: lines for key, lines in existing_segments if key is not None
    }

    stale: list[str] = []
    for deviation in deviations:
        if deviation.action == "removed":
            if deviation.job not in render_jobs:
                stale.append(
                    f"declared deviation no longer stands: "
                    f"{deviation.describe()} — a fresh "
                    "generation carries no such job, so "
                    "there is nothing left to remove. "
                    "Remove the declaration from "
                    f"{DECLARATIONS_REL}, or restore the "
                    "surface that earns the job."
                )
        else:  # added
            if deviation.job in render_jobs:
                stale.append(
                    f"declared deviation no longer stands: "
                    f"{deviation.describe()} — a fresh "
                    "generation now emits that job, so the "
                    "declaration's premise is gone. Remove "
                    f"the declaration from {DECLARATIONS_REL}."
                )
            elif deviation.job not in standing_jobs:
                stale.append(
                    f"declared deviation not in effect: "
                    f"{deviation.describe()} — the "
                    "installed file carries no such job, "
                    "so there is no block for the render "
                    "to preserve. Add the job to the file, "
                    "or remove the declaration."
                )
    if stale:
        return None, stale

    removed = {d.job for d in deviations if d.action == "removed"}
    added = {d.job for d in deviations if d.action == "added"}
    kept = [
        (key, segment)
        for key, segment in fresh_segments
        if key not in removed
    ]
    carried = [
        (key, segment)
        for key, segment in existing_segments
        if key in added
    ]
    lines = list(fresh_head)
    for key, segment in kept:
        lines += segment
    for key, segment in carried:
        # A carried block standing after the fresh render's
        # last entry needs the blank separator the file's
        # own shape puts between entries, where the fresh
        # tail does not already end in one.
        if lines and lines[-1].strip():
            lines.append("")
        lines += segment
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n", []


def unchecked_deviations(
    deviations: list[Deviation], checked_files: set[str]
) -> list[str]:
    """The stale findings for declarations naming a file
    the check did not judge: the file does not stand as a
    generated workflow under this tree, so the deviation
    recorded on it cannot stand either."""
    lines: list[str] = []
    for deviation in deviations:
        if deviation.file in checked_files:
            continue
        lines.append(
            f"declared deviation cannot stand: "
            f"{deviation.describe()} — that file does not "
            "stand as a generated workflow under this "
            "tree, so there is no deviation on it to "
            f"record. Remove the declaration from "
            f"{DECLARATIONS_REL}."
        )
    return lines


_REMAINDER_KEYS = {"file", "kind", "reason"}
_WORKFLOW_PATH_RE = re.compile(r"^\.github/workflows/[A-Za-z0-9._-]+\.yml$")


@dataclass(frozen=True)
class Remainder:
    """One declared remainder (issue #1734): a hand-owned
    workflow standing outside the generated set, its class
    in the tree's own words, and what stands there and
    why — the register's account of the remainder, so a
    hand-owned workflow that interacts with the generated
    form stands named in the register and not only in its
    own header.
    """

    file: str
    kind: str
    reason: str

    def describe(self) -> str:
        """The record in one line, for the read's face."""
        return f"{self.file} ({self.kind}) — {self.reason}"


def read_remainders(root: Path) -> tuple[list[Remainder], list[str]]:
    """(remainders, problems) for a tree's declaration file.

    The remainder half of :func:`read_deviations`' read:
    the same file, the same discipline — a tree with no
    declaration file declares no remainders, and a file
    that stands but cannot be read yields problems in
    plain words and no remainders, so the check refuses
    on the record it cannot read rather than judging
    against half of it.
    """
    path = tree_path(root, DECLARATIONS_REL)
    if not path.is_file():
        return [], []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        return [], [
            f"{DECLARATIONS_REL} could not be read as a "
            f"deviation declaration ({exc}), so the "
            "remainders it records cannot be told from it."
        ]
    entries = data.get("remainder", [])
    if not isinstance(entries, list):
        return [], [
            f"{DECLARATIONS_REL} declares its remainders "
            "in a shape the declaration does not carry "
            "(remainder is not a list of tables), so the "
            "remainders it records cannot be told from it."
        ]
    problems: list[str] = []
    remainders: list[Remainder] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries, start=1):
        where = f"{DECLARATIONS_REL} remainder entry {index}"
        if not isinstance(entry, dict):
            problems.append(
                f"{where} is not a table, so the remainder "
                "it means to record cannot be told from it."
            )
            continue
        for key in entry:
            if key not in _REMAINDER_KEYS:
                problems.append(
                    f"{where} carries a {key!r} key the "
                    "declaration's shape does not carry "
                    "(file, kind and reason are its keys), "
                    "so the record cannot be read as written."
                )
        file = entry.get("file")
        if not isinstance(file, str) or not _WORKFLOW_PATH_RE.match(
            file.strip()
        ):
            problems.append(
                f"{where} names no workflow file the "
                f"declaration can carry (file is {file!r}; "
                "write the workflow's path, as it stands "
                "under .github/workflows/)."
            )
            continue
        kind = entry.get("kind")
        if not isinstance(kind, str) or not kind.strip():
            problems.append(
                f"{where} (file {file.strip()}) records no "
                "kind; a remainder names its class — the "
                "trigger class, the hand-owned form — so "
                "an entry without its kind is not a record."
            )
            continue
        reason = entry.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            problems.append(
                f"{where} (file {file.strip()}) records no "
                "reason; a remainder names what stands "
                "there and why, so an entry without its "
                "reason is not a record."
            )
            continue
        if file.strip() in seen:
            problems.append(
                f"{where} declares {file.strip()} a second "
                "time; one workflow carries one remainder "
                "record, so the record contradicts itself."
            )
            continue
        seen.add(file.strip())
        remainders.append(
            Remainder(
                file=file.strip(),
                kind=" ".join(kind.split()),
                reason=" ".join(reason.split()),
            )
        )
    if problems:
        return [], problems
    return remainders, []


def judge_remainders(
    root: Path, remainders: list[Remainder]
) -> tuple[list[str], list[Remainder], str | None]:
    """The drift read's remainder judgement (issue #1734):
    each declared remainder's file must stand in the
    tree. Returns (lines, in-effect remainders, error):
    the records in effect are named on the read's face
    with their kinds and reasons, and a record whose file
    has gone is a named stale finding — the register and
    the files agree, or the read says where they do not.
    """
    lines: list[str] = []
    in_effect: list[Remainder] = []
    error: str | None = None
    for remainder in remainders:
        if (root / remainder.file).is_file():
            in_effect.append(remainder)
        else:
            lines.append(
                f"declared remainder cannot stand: "
                f"{remainder.describe()} — that file does "
                "not stand under this tree, so there is no "
                f"remainder on it to record. Remove the "
                f"declaration from {DECLARATIONS_REL}."
            )
            error = error or "remainder-stale"
    if in_effect:
        lines.append(
            "The tree's declared remainders stand in its "
            f"register ({DECLARATIONS_REL}):"
        )
        lines += [
            f"  declared remainder: {remainder.describe()}"
            for remainder in in_effect
        ]
    return lines, in_effect, error
