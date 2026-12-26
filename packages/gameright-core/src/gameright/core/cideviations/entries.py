from __future__ import annotations
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from ..doclayout import tree_path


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
