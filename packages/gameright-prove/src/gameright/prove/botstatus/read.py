from __future__ import annotations
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from gameright.core.found import (
    Found,
    _git,
    _missing_root,
    _root,
    _walk,
    parse_routes,
    task_owners,
)
from gameright.core.doclayout import tree_path


CONSTITUTION_REL = "protocol/maintenance.md"


STATE_REL = "design/bot-status.json"


WARN_BASELINE_REL = "design/warnscan-baseline.json"


TASKS_REL = "design/tasks"


# Punch items printed per job before the count of the rest. The
# stdout budget is 32 lines (the contract's, raised from 30 by
# the claims-sweep pair's about entry, issue #837); the header,
# the wake line and the next-job block take six, so three items
# a job keeps even a five-job table with work everywhere inside
# it.
ITEMS_SHOWN = 3


_FENCE_RE = re.compile(r"```[^\n]*\n(.*?)```", re.S)


@dataclass
class JobMeasure:
    """One job's measured standing: its punch list, or why there
    is no list to show."""

    state: str  # "items" | "quiet" | "unmeasured" | "error"
    headline: str
    items: list[str] = field(default_factory=list)
    counts: dict = field(default_factory=dict)


def read_job_table(root: Path) -> tuple[list[tuple[str, str, tuple[str, ...]]], str]:
    """(jobs, problem) for the tree's laid-down job table.

    Jobs are (id, goal, tools) in the table's own order, read from
    the data block of ``protocol/maintenance.md`` — the fenced
    block ``gameright.core.found.parse_routes`` reads that
    carries a top-level ``jobs`` mapping. A tree with no
    constitution, an unreadable one, or one whose table cannot
    be parsed comes back as a plain-words problem: the table is
    the one input this report routes by, so a broken one is
    refused, never replaced with a built-in copy.
    """
    path = tree_path(root, CONSTITUTION_REL)
    if not path.is_file():
        return [], (
            f"no Maintenance constitution at {CONSTITUTION_REL} under "
            f"{root}: the job table bot-status routes by lives there. "
            "Lay the starter down (`gameright setup starter`) to adopt "
            "it. Nothing was measured and nothing was recorded."
        )
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        detail = exc.strerror if isinstance(exc, OSError) and exc.strerror else str(exc)
        return [], (
            f"the constitution at {CONSTITUTION_REL} cannot be read: "
            f"{detail}. Nothing was measured and nothing was recorded."
        )
    def _jobs_table(body: str) -> dict | None:
        for block in _FENCE_RE.findall(body):
            data = parse_routes(block)
            if isinstance(data, dict) and isinstance(data.get("jobs"), dict):
                return data["jobs"]
        return None

    table = _jobs_table(text)
    if table is None:
        # The constitution's job table may stand on its topic page
        # beside the front page, protocol/maintenance/the-job-table.md.
        topic = path.parent / "maintenance" / "the-job-table.md"
        if topic.is_file():
            try:
                table = _jobs_table(topic.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError):
                table = None
    if table is None:
        return [], (
            f"the constitution at {CONSTITUTION_REL} carries no "
            "parseable job table: no fenced block in it parses to a "
            "top-level `jobs` mapping in the routes subset shape. "
            "The starter lays the table down as such a block; restore "
            "it from `gameright setup starter` output. Nothing was "
            "measured and nothing was recorded."
        )
    jobs: list[tuple[str, str, tuple[str, ...]]] = []
    for job_id, entry in table.items():
        if not isinstance(entry, dict):
            return [], (
                f"the constitution's job table names {job_id!r} as "
                f"{entry!r}, not a mapping of goal and tools. Fix the "
                "table in protocol/maintenance.md. Nothing was measured."
            )
        goal = entry.get("goal")
        tools = entry.get("tools")
        if not isinstance(goal, str) or not goal.strip():
            return [], (
                f"the constitution's job table gives {job_id!r} no "
                "goal statement: a job is its goal, so the entry "
                "needs a `goal:` line. Nothing was measured."
            )
        if not isinstance(tools, list) or not all(
            isinstance(tool, str) for tool in tools
        ):
            return [], (
                f"the constitution's job table gives {job_id!r} a "
                "`tools:` that is not a list of command names. "
                "Nothing was measured."
            )
        jobs.append((job_id, goal, tuple(tools)))
    if not jobs:
        return [], (
            "the constitution's job table is empty: there are no "
            "jobs to route to. Nothing was measured."
        )
    return jobs, ""


def _head(root: Path) -> tuple[str, str]:
    """(HEAD commit, branch) for the tree, or ("", "") when git
    cannot name one (not a checkout, no commits yet)."""
    code, out, _err = _git(root, "rev-parse", "HEAD")
    if code != 0 or not out.strip():
        return "", ""
    head = out.strip()
    code, out, _err = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    branch = out.strip() if code == 0 else ""
    return head, branch if branch and branch != "HEAD" else ""


def _read_state(root: Path) -> dict | None:
    path = tree_path(root, STATE_REL)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None
