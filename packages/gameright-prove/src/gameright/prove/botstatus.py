"""``gameright status bot-status``: the Refactorer's standing worklist.

The demo harness had a job loop (its ``tools/bot_status.py``, work
in ``bot_punch_list.py``): CI woke the Bot when main moved, the Bot
read a punch list — the caps' own over-floor counts, the staged
reuse brief, the open task queue — took the top job, shipped one
PR, and stopped. The constitution GameRight's starter lays down
(``protocol/refactorer.md``, issue #274) charters the jobs as goal
statements in a table rendered twice from one source — prose, and a
data block in the routes subset shape. This command is the loop
that routes by that table (issue #275): it reads the tree's OWN
laid-down table (never a hardcoded copy), measures every job's
punch list with the checks the table names, and prints the one
answer a woken Refactorer needs first — the next job, its goal
quoted from the table, and its first item.

The measurements are the checks' own, never re-derived here:

    size-sweep  ``prove file-cap``'s over-floor rows (plus
                ``prove script-cap``'s, merged, when the Godot
                toolset is installed), and the sweep band — the
                checks' own BAND rows (issue #278): the files
                at or over a type's band floor and under its
                cap, reported by the cap checks themselves,
                never re-walked or recomputed here. The band is
                working pressure inside a sweep, not a wake
                reason: the demo's rule stands (over-floor 0 is
                a quiet tree), so routing keys on over-floor
                rows alone.
    extract     ``prove dupes`` in gate mode: the duplicate
                groups no allowlist entry confesses (NEW), the
                allowlist entries naming code that no longer
                stands (STALE), and entries without a why.
    relocate    ``doc code-map check``'s UNMAPPED / MISSING /
                DUPLICATE rows, plus script-cap's STRAY scripts
                (a file outside the code roots is a file not
                living where its system claims).
    docs-sweep  ``prove docs-size`` at the limit — and under
                the tiers, where it declares them — the tree's
                prove ruleset declares (the built-in defaults
                where it declares none).
    warnscan    the saved baseline the constitution's Boot
                names: ``design/warnscan-baseline.json``. A
                Godot tree with none saved has the job's first
                work standing as a punch item; a saved baseline
                is reported with its finding count — the new
                warnings beyond it are the job's own live run
                to measure, and a status read does not launch
                the engine to fake one.

Beside the jobs stands the queue half of the demo's punch
list: the tree's open tasks (``design/tasks/``, read through
the doc toolset's own loader, ``gameright.doc.tasks`` — never
re-parsed here). The demo's opt queue was the Bot's own task
files (owner ``bot``, ``opt-*`` ids); the task surface dropped
its closed owner vocabulary when it was ported (issue #163),
so the queue here is the tree's whole standing queue, in the
surface's own index order (declared owners first, then owner,
then id), each item naming its owner, its status, its title
and what it needs. The queue is not routed to — routing is
the job table's — but a report that called a tree quiet while
handed-over work stood in its queue would hide half the punch
list, so standing tasks hold the verdict at INFO. A tree with
no ``design/tasks/`` has not adopted the surface (issue
#160's à-la-carte posture) and is told so plainly: that is a
fact about the tree, not missing work, and it does not hold
the verdict. An adopted queue with no task files says it is
empty; a queue the doc toolset's absence leaves unread is
not measured, and holds the verdict the way an unmeasured
job does.

The demo punch list's remaining element, the staged reuse
brief — the numbered ``## Brief`` section of the demo's
``design/reuse-map.md``, worked as a job of its own — is
deliberately not read here, and the disposition is recorded
so the absence is not a silence (issue #551): the
constitution's job table charters no reuse job, and no
reuse-map surface exists in the toolset for a brief to be
staged in. The brief's function — work staged ahead by
another session for the woken one, which the worker must
never invent — is carried by the task surface above: in
this shape a staged directive is a task file, carrying an
owner, a done-when and a resume line, and the queue is
where it stands. The reuse map's other face — where
extracted code already lives, so a sweep reuses an owner
instead of growing a copy — is the extract job's ground:
the dupes allowlist confesses the standing duplicates with
their whys, and ``prove extract`` routes code to its owner.

A job whose measurement surface does not exist in the tree (no
Godot toolset for the dupes sweep, no code map to judge against,
no Godot project to scan) reports that plainly as not measured,
naming what is missing — never as an empty list dressed as
"nothing to do" (issue #64's rule: no PASS over an empty
universe). A job the table names but this tool wires no
measurement for is reported the same way. Only when every job
was measured, every list is empty, and the task queue stands
empty (or was never adopted) does the report PASS: a quiet
tree is a result, and the report says which jobs were
actually measured to earn it.

Wake-on-main-move: a run records the HEAD commit it measured at
in ``design/bot-status.json`` — the tree's bookkeeping home,
beside the status packet's watermarks and the warnscan baseline
convention above. The next run compares: main moved (the old and
new commits, and how many commits between them, or that the
history was rewritten), main unmoved, or no earlier measurement
(this run is the baseline). The punch list is measured fresh
either way; the record exists so a cutter booting against a
moved main is TOLD the ground shifted, instead of trusting
numbers from a tree that is no longer there. ``--dry-run``
measures and reports but records nothing. A tree with no git
history to stand on is told plainly that the wake signal cannot
be tracked there, and nothing is recorded.

MCP classification (see ``gameright.core.mcp.ACCESS``): a run is
a **write** — it records the wake state — except under
``--dry-run``, which writes nothing.
"""
from __future__ import annotations

import importlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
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

from .prove import DOCS_SIZE_BYTES, docs_size, file_cap, prove_ruleset
from gameright.core.doclayout import tree_path

CONSTITUTION_REL = "protocol/refactorer.md"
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


# --------------------------------------------------------------------------
# the job table — the tree's own constitution, parsed
# --------------------------------------------------------------------------


def read_job_table(root: Path) -> tuple[list[tuple[str, str, tuple[str, ...]]], str]:
    """(jobs, problem) for the tree's laid-down job table.

    Jobs are (id, goal, tools) in the table's own order, read from
    the data block of ``protocol/refactorer.md`` — the fenced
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
            f"no Refactorer constitution at {CONSTITUTION_REL} under "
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
        # beside the front page, protocol/refactorer/the-job-table.md.
        topic = path.parent / "refactorer" / "the-job-table.md"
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
                "table in protocol/refactorer.md. Nothing was measured."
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


# --------------------------------------------------------------------------
# wake-on-main-move — the recorded HEAD vs the tree's HEAD now
# --------------------------------------------------------------------------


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


def _wake_line(root: Path, head: str, state: dict | None, *, dry_run: bool) -> str:
    """The wake report: how this run's ground compares to the
    last recorded measurement."""
    if not head:
        return (
            "wake: this tree has no git HEAD to stand on (not a "
            "checkout, or no commits yet), so main-move cannot be "
            "tracked and no state was recorded."
        )
    short = head[:12]
    if state is None:
        verb = "would be recorded" if dry_run else "recorded"
        if (tree_path(root, STATE_REL)).is_file():
            return (
                f"wake: the recorded state at {STATE_REL} could not "
                "be read as a measurement record, so this run is "
                f"treated as a fresh baseline, {verb} at {short}."
            )
        return (
            f"wake: no earlier measurement is on record — this run "
            f"is the baseline, {verb} at {short} in {STATE_REL}."
        )
    old = str(state.get("head", ""))
    if old == head:
        when = str(state.get("measured_at", "") or "an unrecorded time")
        return (
            f"wake: main has not moved since the last measurement "
            f"({short}, {when}); the list below is re-measured "
            "against the same ground."
        )
    code, out, _err = _git(root, "rev-list", "--count", f"{old}..{head}")
    if code == 0 and out.strip().isdigit():
        moved = f"{int(out.strip())} commit(s) on"
        return (
            f"wake: main moved since the last measurement — "
            f"{old[:12]} -> {short}, {moved} since it was taken. "
            "The list below is measured fresh on the new ground."
        )
    return (
        f"wake: main moved since the last measurement — "
        f"{old[:12]} -> {short}, and the recorded commit is not "
        "an ancestor of this HEAD (history rewritten or diverged). "
        "The list below is measured fresh on the new ground."
    )


def _write_state(root: Path, head: str, branch: str) -> str:
    """Record this measurement's HEAD; returns "" or the problem."""
    path = tree_path(root, STATE_REL)
    payload = {
        "head": head,
        "branch": branch,
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    except OSError as exc:
        return f"the wake state could not be recorded at {STATE_REL}: {exc.strerror or exc}"
    return ""


# --------------------------------------------------------------------------
# the measurements — one per job the starter's table names
# --------------------------------------------------------------------------


def _optional_builder(module_name: str, func_name: str):
    """Resolve one sibling toolset's builder, or None when that
    toolset is not installed — prove.py's lazy-import discipline,
    generalised past the Godot side: an absent toolset degrades
    the job that needs it to a plain-words not-measured, never
    a hard dependency and never a crash."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _optional_module(module_name: str):
    """Resolve one sibling toolset's module, or None when that
    toolset is not installed — _optional_builder for a surface
    more than one of whose functions the caller reads."""
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return None


class _Tree:
    """The shared check results: file-cap and script-cap are each
    measured once, however many jobs read them (size-sweep reads
    both; relocate reads script-cap's strays)."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._file_cap: Found | None = None
        self._script_cap: Found | None = None
        self._script_cap_seen = False

    def file_cap(self) -> Found:
        if self._file_cap is None:
            self._file_cap = file_cap(self.root)
        return self._file_cap

    def script_cap(self) -> Found | None:
        """script-cap's result, or None when the Godot toolset is
        not installed."""
        if not self._script_cap_seen:
            self._script_cap_seen = True
            builder = _optional_builder("gameright.godot.prove", "script_cap")
            if builder is not None:
                self._script_cap = builder(self.root)
        return self._script_cap

    def has_gd_files(self) -> bool:
        for dirpath, filenames in _walk(self.root):
            if any(name.lower().endswith(".gd") for name in filenames):
                return True
        return False


def _cap_items(found: Found) -> tuple[list[str], list[str], list[str], list[str]]:
    """(over, dupe, stray, band) punch items from a cap check's lines.

    The cap checks print machine rows — ``OVER\\t<size>\\t<rel>
    ...``, ``BAND\\t<size>\\t<rel> ...``, ``DUPE\\t<base>\\t<paths>``,
    ``STRAY\\t<rel>`` — and this is a consumer of those rows, the
    way session module consumes run-log rows: the checks' own output,
    reformatted for the worklist, never re-measured."""
    over: list[str] = []
    dupe: list[str] = []
    stray: list[str] = []
    band: list[str] = []
    for line in found.lines:
        if line.startswith("OVER\t") or line.startswith("BAND\t"):
            _tag, size, tail = line.split("\t", 2)
            rel, _sep, detail = tail.partition(" (")
            item = f"{rel} bytes={size}" + (f" ({detail}" if detail else "")
            (over if line.startswith("OVER\t") else band).append(item)
        elif line.startswith("DUPE\t"):
            _tag, base, paths = line.split("\t", 2)
            dupe.append(f"duplicate basename {base}: {paths}")
        elif line.startswith("STRAY\t"):
            stray.append(line.split("\t", 1)[1])
    return over, dupe, stray, band


def _measure_size_sweep(tree: _Tree) -> JobMeasure:
    found = tree.file_cap()
    if found.fields.get("error"):
        detail = found.lines[0] if found.lines else str(found.fields["error"])
        return JobMeasure(
            "error",
            f"file-cap could not measure: {detail}",
            counts={"error": found.fields["error"]},
        )
    if not found.fields.get("checked"):
        return JobMeasure(
            "unmeasured",
            "file-cap examined nothing here: " + " ".join(found.lines),
        )
    over, dupe, _stray, band = _cap_items(found)
    seen = {item.split(" bytes=")[0] for item in over}
    band_seen = seen | {item.split(" bytes=")[0] for item in band}
    notes: list[str] = []
    script_cap = tree.script_cap()
    if script_cap is not None and not script_cap.fields.get("error"):
        sc_over, sc_dupe, _sc_stray, sc_band = _cap_items(script_cap)
        for item in sc_over:
            if item.split(" bytes=")[0] not in seen:
                over.append(item)
                seen.add(item.split(" bytes=")[0])
                band_seen.add(item.split(" bytes=")[0])
        known_dupe = set(dupe)
        for item in sc_dupe:
            if item not in known_dupe:
                dupe.append(item)
        for item in sc_band:
            if item.split(" bytes=")[0] not in band_seen:
                band.append(item)
                band_seen.add(item.split(" bytes=")[0])
    elif script_cap is None and tree.has_gd_files():
        notes.append(
            "script-cap not measured: the Godot toolset "
            "(gameright-godot) is not installed for this Python"
        )
    # A file in file-cap's band but over script-cap's lower cap
    # (the two checks' limits can differ) is over, not pressure:
    # the merged over set wins the path.
    band = [item for item in band if item.split(" bytes=")[0] not in seen]
    parts: list[str] = []
    if over:
        parts.append(f"{len(over)} over the floor")
    if band:
        parts.append(f"{len(band)} in the sweep band")
    if dupe:
        parts.append(f"{len(dupe)} duplicate basenames")
    headline = ", ".join(parts) if parts else "nothing over the floor, band empty"
    if notes:
        headline += " — " + "; ".join(notes)
    items = over + dupe
    return JobMeasure(
        "items" if items else "quiet",
        headline,
        items=items,
        counts={"over": len(over), "band": len(band), "dupes": len(dupe)},
    )


def _measure_extract(tree: _Tree) -> JobMeasure:
    dupes_check = _optional_builder("gameright.godot.prove", "dupes_check")
    if dupes_check is None:
        return JobMeasure(
            "unmeasured",
            "the dupes sweep lives in the Godot toolset "
            "(gameright-godot), which is not installed for this "
            "Python — install it to measure this job",
        )
    found = dupes_check(tree.root, gate=True)
    if found.fields.get("godot_qa") == "missing":
        return JobMeasure(
            "unmeasured",
            "the dupes sweep's godot_qa kit is not importable for "
            "this Python: " + " ".join(found.lines),
        )
    if found.status == "FAIL" and "new" not in found.fields:
        problem = found.lines[-1] if found.lines else "the dupes gate could not run"
        return JobMeasure("error", f"the dupes gate could not run: {problem}")
    items: list[str] = []
    for line in found.lines:
        if line.startswith("NEW "):
            items.append(line[4:])
        elif line.startswith("STALE "):
            items.append(line)
    new = int(found.fields.get("new", 0))
    stale = int(found.fields.get("stale", 0))
    nowhy = int(found.fields.get("nowhy", 0))
    kept = int(found.fields.get("kept", 0))
    findings = int(found.fields.get("findings", 0))
    parts: list[str] = []
    if new:
        parts.append(f"{new} duplicate group(s) no allowlist entry confesses")
    if stale:
        parts.append(f"{stale} stale allowlist entr(ies)")
    if nowhy:
        parts.append(f"{nowhy} allowlist entr(ies) without a why")
    if not parts:
        parts.append(
            f"{findings} duplicate group(s) standing, every gated one "
            "confessed in the allowlist" if findings else "no duplicates standing"
        )
    return JobMeasure(
        "items" if items or nowhy else "quiet",
        ", ".join(parts),
        items=items,
        counts={"new": new, "stale": stale, "nowhy": nowhy, "kept": kept,
                "findings": findings},
    )


def _measure_relocate(tree: _Tree) -> JobMeasure:
    items: list[str] = []
    script_cap = tree.script_cap()
    if script_cap is not None and not script_cap.fields.get("error"):
        _o, _d, strays, _b = _cap_items(script_cap)
        items += [f"STRAY {rel} (outside the code roots)" for rel in strays]
    build_check = _optional_builder("gameright.doc.codemap", "build_check")
    if build_check is None:
        if items:
            return JobMeasure(
                "items",
                f"{len(items)} stray script(s) outside the code roots — "
                "and the code-map half is not measured: the doc "
                "toolset (gameright-doc) is not installed for this Python",
                items=items,
                counts={"strays": len(items)},
            )
        return JobMeasure(
            "unmeasured",
            "the code-map check lives in the doc toolset "
            "(gameright-doc), which is not installed for this "
            "Python — install it to measure this job",
        )
    found = build_check(tree.root)
    error = found.fields.get("error")
    if error == "missing-code-map":
        if items:
            return JobMeasure(
                "items",
                f"{len(items)} stray script(s) outside the code roots — "
                "and no code map at design/code-map.md to judge the "
                "rest against",
                items=items,
                counts={"strays": len(items)},
            )
        return JobMeasure(
            "unmeasured",
            "no code map at design/code-map.md — relocate judges "
            "every file against the map's rows, and this tree "
            "carries none, so there is nothing to judge against",
        )
    if error:
        problem = found.lines[2] if len(found.lines) > 2 else (
            found.lines[0] if found.lines else error
        )
        return JobMeasure(
            "error", f"the code-map check could not run: {problem}",
            counts={"error": error},
        )
    if not found.fields.get("scripts") and found.status == "INFO":
        return JobMeasure(
            "unmeasured",
            "the code-map check examined no live code here: "
            + " ".join(found.lines[4:]),
        )
    map_items = [
        line for line in found.lines
        if line.startswith(("UNMAPPED ", "MISSING ", "DUPLICATE "))
    ]
    items += map_items
    unmapped = int(found.fields.get("unmapped", 0))
    missing = int(found.fields.get("missing", 0))
    duplicate = int(found.fields.get("duplicate", 0))
    strays = len(items) - len(map_items)
    parts: list[str] = []
    if unmapped:
        parts.append(f"{unmapped} unmapped")
    if missing:
        parts.append(f"{missing} missing")
    if duplicate:
        parts.append(f"{duplicate} in two rows")
    if strays:
        parts.append(f"{strays} stray(s) outside the code roots")
    return JobMeasure(
        "items" if items else "quiet",
        ", ".join(parts) if parts else "every file where its system claims",
        items=items,
        counts={"unmapped": unmapped, "missing": missing,
                "duplicate": duplicate, "strays": strays},
    )


def _measure_docs_sweep(tree: _Tree) -> JobMeasure:
    rules, problem = prove_ruleset(tree.root)
    limit = DOCS_SIZE_BYTES
    tiers: tuple = ()
    components: tuple = ()
    note = ""
    if problem:
        note = (
            f" — design/prove_rules.yaml could not be read ({problem}); "
            f"the default limit {DOCS_SIZE_BYTES} was used"
        )
    elif rules is not None:
        declared = rules.get("docs-size", {}).get("limit")
        if declared is not None:
            limit = int(declared)
        tiers = tuple(rules.get("docs-size", {}).get("tiers") or ())
        components = tuple(rules.get("docs-size", {}).get("components") or ())
    found = docs_size(tree.root, limit=limit, tiers=tiers, components=components)
    if not found.fields.get("files"):
        return JobMeasure(
            "unmeasured",
            "docs-size found no Markdown docs under this tree "
            "(root, design/, docs/, .grok/skills/)" + note,
        )
    over = int(found.fields.get("over", 0))
    files = int(found.fields.get("files", 0))
    items = [
        line[len("OVER "):] for line in found.lines[1:]
        if line.startswith("OVER ")
    ]
    if tiers:
        headline = f"{over} of {files} docs over their tier budgets"
        counts = {"over": over, "files": files, "limit": limit,
                  "tiers": len(tiers)}
    else:
        headline = f"{over} of {files} docs over the {limit}-byte budget"
        counts = {"over": over, "files": files, "limit": limit}
    return JobMeasure(
        "items" if items else "quiet",
        headline + note,
        items=items,
        counts=counts,
    )


def _measure_warnscan(tree: _Tree) -> JobMeasure:
    root = tree.root
    if not (root / "project.godot").is_file():
        return JobMeasure(
            "unmeasured",
            "no project.godot under this tree: warnscan parses a "
            "Godot project's run output, and this tree has no "
            "Godot run to scan",
        )
    baseline = tree_path(root, WARN_BASELINE_REL)
    if not baseline.is_file():
        return JobMeasure(
            "items",
            "no warnscan baseline saved",
            items=[
                f"no baseline at {WARN_BASELINE_REL} — the job's "
                f"first work is `gameright prove warnscan "
                f"--save-baseline {WARN_BASELINE_REL}`"
            ],
            counts={"baseline": 0},
        )
    try:
        data = json.loads(baseline.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return JobMeasure(
            "error",
            f"the warnscan baseline at {WARN_BASELINE_REL} is not "
            f"readable JSON: {exc}",
            counts={"error": "baseline-unreadable"},
        )
    if not isinstance(data, list):
        return JobMeasure(
            "error",
            f"the warnscan baseline at {WARN_BASELINE_REL} is not "
            "a list of findings, so no count stands on it",
            counts={"error": "baseline-not-a-list"},
        )
    return JobMeasure(
        "quiet",
        f"baseline saved at {WARN_BASELINE_REL} ({len(data)} "
        "findings); new warnings beyond it are the job's own run "
        f"to measure (`gameright prove warnscan --baseline "
        f"{WARN_BASELINE_REL}`) — a status read does not launch "
        "the engine",
        counts={"baseline": len(data)},
    )


_MEASURERS = {
    "size-sweep": _measure_size_sweep,
    "extract": _measure_extract,
    "relocate": _measure_relocate,
    "docs-sweep": _measure_docs_sweep,
    "warnscan": _measure_warnscan,
}


# --------------------------------------------------------------------------
# the task queue — the punch list's other half, beside the jobs
# --------------------------------------------------------------------------


@dataclass
class QueueMeasure:
    """The tree's open task queue: its standing items, or why
    there is no queue to show."""

    state: str  # "open" | "empty" | "not-adopted" | "unmeasured"
    headline: str
    items: list[str] = field(default_factory=list)
    counts: dict = field(default_factory=dict)


def _measure_task_queue(root: Path) -> QueueMeasure:
    """The open tasks standing in the tree's design/tasks/,
    read through the doc toolset's own loader — the rows are
    the surface's, reformatted for the worklist, never
    re-parsed here (the _cap_items discipline)."""
    if not (tree_path(root, TASKS_REL)).is_dir():
        return QueueMeasure(
            "not-adopted",
            "not adopted — this tree has no design/tasks/ "
            "folder, so no work is handed over through the task "
            "queue here (`gameright doc task` is the surface; "
            "a tree adopts it by laying the folder down)",
            counts={"tasks": 0},
        )
    tasks_module = _optional_module("gameright.doc.tasks")
    load_tasks = getattr(tasks_module, "load_tasks", None)
    if load_tasks is None:
        return QueueMeasure(
            "unmeasured",
            "not measured — the task surface lives in the doc "
            "toolset (gameright-doc), which is not installed "
            "for this Python — install it to read the queue",
            counts={"tasks": 0},
        )
    split_needs = getattr(tasks_module, "split_needs", None)
    tasks = load_tasks(root)
    if not tasks:
        return QueueMeasure(
            "empty",
            "empty — no tasks standing in design/tasks/ "
            "(a finished task is deleted, so no files is no work)",
            counts={"tasks": 0},
        )
    declared, problem = task_owners(root)
    order = {name: i for i, name in enumerate(declared or ())} if not problem else {}

    def sort_key(kv: tuple[str, dict]) -> tuple[int, str, str]:
        tid, task = kv
        owner = task.get("owner", "")
        return (order.get(owner, len(order)), "" if owner in order else owner, tid)

    items: list[str] = []
    by_status: dict[str, int] = {}
    for tid, task in sorted(tasks.items(), key=sort_key):
        status = task.get("status", "")
        if status:
            by_status[status] = by_status.get(status, 0) + 1
        bits = [bit for bit in (task.get("owner", ""), status) if bit]
        line = tid + (f" ({' / '.join(bits)})" if bits else "")
        line += f": {task.get('title', '') or tid}"
        needs = split_needs(task.get("needs", "")) if split_needs else []
        if needs:
            line += f" — needs {', '.join(needs)}"
        items.append(line)
    parts = [
        f"{by_status[status]} {status}"
        for status in ("open", "active", "blocked")
        if by_status.get(status)
    ]
    parts += [
        f"{count} {status}"
        for status, count in sorted(by_status.items())
        if status not in ("open", "active", "blocked")
    ]
    headline = f"{len(items)} task(s) standing in {TASKS_REL}/"
    if parts:
        headline += f" — {', '.join(parts)}"
    return QueueMeasure(
        "open", headline, items=items, counts={"tasks": len(items), **by_status}
    )


# --------------------------------------------------------------------------
# the report
# --------------------------------------------------------------------------


def bot_status(root: Path, *, dry_run: bool = False) -> Found:
    """The Refactorer's standing worklist for one tree: the wake
    line, the next job routed by the tree's own job table, and
    every job's measured punch list."""
    if not root.is_dir():
        return _missing_root(root, "a tree to report bot status for")
    jobs, problem = read_job_table(root)
    if problem:
        return Found(
            lines=[problem],
            status="FAIL",
            fields={"error": "job-table-unusable", "jobs": 0},
        )
    head, branch = _head(root)
    state = _read_state(root)
    tree = _Tree(root)
    measures: dict[str, JobMeasure] = {}
    for job_id, _goal, _tools in jobs:
        measurer = _MEASURERS.get(job_id)
        if measurer is None:
            measures[job_id] = JobMeasure(
                "unmeasured",
                "this tool wires no measurement for this job yet — "
                "the job is the constitution's, the gap is the tool's",
            )
        else:
            measures[job_id] = measurer(tree)

    queue = _measure_task_queue(root)
    next_id = next(
        (job_id for job_id, _g, _t in jobs if measures[job_id].state == "items"),
        "",
    )
    goals = {job_id: goal for job_id, goal, _t in jobs}
    lines = [f"bot-status: {root}"]
    lines.append(_wake_line(root, head, state, dry_run=dry_run))
    if next_id:
        lines.append(
            f"next job: {next_id} — one job, one change, on a branch "
            f"named refactorer/{next_id}, then stop and report"
        )
        lines.append(f"  goal: {goals[next_id]}")
        lines.append(f"  first item: {measures[next_id].items[0]}")
    else:
        unmeasured = sum(1 for m in measures.values() if m.state == "unmeasured")
        if unmeasured or queue.state == "unmeasured":
            reasons = []
            if unmeasured:
                reasons.append(
                    f"{unmeasured} job(s) could not be measured here "
                    "(named below)"
                )
            if queue.state == "unmeasured":
                reasons.append("the task queue could not be read here (named below)")
            lines.append(
                "next job: none — no measured job has work standing; "
                + "; ".join(reasons)
                + ", so the tree is not certified quiet"
            )
        elif queue.state == "open":
            lines.append(
                "next job: none — every job's list is empty, but the "
                "task queue below stands open: handed-over work is "
                "still standing in this tree."
            )
        else:
            lines.append(
                "next job: none — every job's list is empty. A quiet "
                "tree is a result, not a reason to invent work."
            )
    lines.append(f"task queue: {queue.headline}")
    for item in queue.items[:ITEMS_SHOWN]:
        lines.append(f"  {item}")
    if len(queue.items) > ITEMS_SHOWN:
        lines.append(
            f"  ... and {len(queue.items) - ITEMS_SHOWN} more "
            "(`gameright doc task list` names them all)"
        )
    for job_id, _goal, _tools in jobs:
        measure = measures[job_id]
        if measure.state == "unmeasured":
            lines.append(f"{job_id}: not measured — {measure.headline}")
            continue
        if measure.state == "error":
            lines.append(f"{job_id}: MEASUREMENT FAILED — {measure.headline}")
            continue
        lines.append(f"{job_id}: {measure.headline}")
        for item in measure.items[:ITEMS_SHOWN]:
            lines.append(f"  {item}")
        if len(measure.items) > ITEMS_SHOWN:
            lines.append(
                f"  ... and {len(measure.items) - ITEMS_SHOWN} more "
                "(the job's own check names them all)"
            )
    fields: dict = {
        "jobs": len(jobs),
        "with_items": sum(1 for m in measures.values() if m.state == "items"),
        "unmeasured": sum(1 for m in measures.values() if m.state == "unmeasured"),
        "items": sum(len(m.items) for m in measures.values()),
        "next_job": next_id,
        "tasks": len(queue.items),
        "task_queue": queue.state,
        "head": head[:12] if head else "",
        "state": STATE_REL,
    }
    if any(m.state == "error" for m in measures.values()):
        status = "FAIL"
    elif next_id or fields["unmeasured"] or queue.state in ("open", "unmeasured"):
        status = "INFO"
    else:
        status = "PASS"
    if head and not dry_run:
        write_problem = _write_state(root, head, branch)
        if write_problem:
            lines.append(write_problem)
            fields["state"] = "write-failed"
    if dry_run:
        fields["state"] = "dry-run"
    return Found(lines=lines, status=status, fields=fields)


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def bot_status_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        bot_status(
            _root(ctx),
            dry_run=bool(getattr(ctx.args, "dry_run", False)),
        ),
    )
