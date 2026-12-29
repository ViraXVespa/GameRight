"""Survey handoff, --from-task/--from-handoff, --unit-done, and --failed modes for gameright slice start."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from . import slicemsg
from .found import Found, _fail, _pass
from .protocolsrc import configured_owner
from .doclayout import tree_path


def run_failed(root: Path) -> Found:
    """List actual failed runs recorded under _logs/*/index.txt."""
    logs_dir = root / "_logs"
    failures: list[str] = []
    if logs_dir.is_dir():
        for idx_file in sorted(logs_dir.glob("*/index.txt")):
            job = idx_file.parent.name
            for raw in idx_file.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                parts = raw.split("\t")
                if len(parts) >= 2:
                    status = parts[1].strip().upper()
                    if status in {"FAIL", "ERROR", "RED"}:
                        reason = parts[3].strip() if len(parts) >= 4 and parts[3].strip() else (parts[2].strip() if len(parts) >= 3 else "failed")
                        failures.append(f"Did not work: {job} {reason}")
    if not failures:
        return _pass(["No failed runs recorded in _logs/."], failed=0)
    return _pass(failures, failed=len(failures))


def _task_path(root: Path, task_id: str) -> Path:
    p = Path(task_id)
    if p.is_absolute() or "/" in task_id or task_id.endswith(".md"):
        return p if p.is_absolute() else (root / p)
    return tree_path(root, 'design') / "tasks" / f"{task_id}.md"


#: The Ledger's three named parts (issue #1371): the handoff's
#: confession — what the User decided, what the survey assumed,
#: and what else it touched. Validation names each part that
#: stands missing or unfilled; a handoff without its Ledger
#: filled is refused, never waved through.
LEDGER_SECTIONS = (
    "Decisions that were the User's",
    "Assumptions carried",
    "Also changed",
)


def _section_body(text: str, heading: str) -> str | None:
    """The body under a ## / ### heading, or None when it stands absent."""
    m = re.search(rf"^#{{2,3}}\s+{re.escape(heading)}\s*$", text, re.M)
    if m is None:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^#{1,3}\s", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def _unfilled_ledger(text: str) -> list[str]:
    """Ledger sections standing missing or unfilled, by name."""
    out = []
    for name in LEDGER_SECTIONS:
        body = _section_body(text, name)
        if body is None or not body.strip() or "TODO" in body:
            out.append(name)
    return out


def _git(root: Path, *args: str) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def _stash_survey_edits(root: Path, rel: str, door: str) -> str:
    """Stash the survey session's edits for the fresh session, and
    say what was done. The handoff file itself never stashes: it is
    the committed task file the fresh session opens from. Every
    outcome — stashed, nothing standing, no git tree — is stated."""
    code, out, _err = _git(root, "status", "--porcelain", "--", ".", f":(exclude){rel}")
    if code != 0:
        return "survey edits: this tree is not a git tree; nothing was stashed."
    if not out.strip():
        return "survey edits: none stood in this tree besides the handoff; nothing was stashed."
    label = door or "survey"
    code, _out, err = _git(
        root, "stash", "push", "--include-untracked",
        "-m", f"slice handoff: survey edits ({label})",
        "--", ".", f":(exclude){rel}")
    if code != 0:
        return (f"survey edits: the stash refused ({err.strip() or 'no reason given'}); "
                "the edits stand in this tree, unstashed.")
    _c, top, _e = _git(root, "stash", "list", "-1", "--format=%gd %s")
    return (f"survey edits: stashed for the fresh session as {top.strip()} "
            "(`git stash apply` there restores them); the handoff file stands outside the stash.")


def run_handoff(root: Path, task_id: str, door: str) -> Found:
    """First call creates a survey handoff skeleton; second call validates and prints owner launch command."""
    owner = configured_owner(root)
    target = _task_path(root, task_id) if task_id else (root / "_logs" / "handoff" / f"{door or 'survey'}.md")
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        addr = door or "DOOR"
        rel = target.relative_to(root).as_posix() if target.is_relative_to(root) else str(target)
        body = "\n".join([
            f"# Survey handoff: {task_id or addr}",
            "",
            f"door: {addr}",
            "units: []",
            "done: []",
            f"resume: gameright slice open {task_id or addr} --door {addr} --prompt-file {rel}",
            "",
            "## Intent",
            "TODO: state the intended outcome in one measurable line.",
            "",
            "## Decisions",
            f"- TODO: record settled design answers from {owner}.",
            "",
            "## The Ledger",
            "",
            "### Decisions that were the User's",
            "- TODO: each decision the User made, in their words where the words carry it.",
            "",
            "### Assumptions carried",
            "- TODO: each assumption this survey carries that no decision settled.",
            "",
            "### Also changed",
            "- TODO: anything else the survey touched, or (none).",
            "",
            "## Selected surfaces and order",
            "- TODO: list surfaces in execution order.",
            "",
            "## Baselines and references",
            "- (none yet)",
            "",
            "## Files and functions",
            "- TODO: list relevant files/symbols.",
            "",
            "## Failed attempts",
            "- (none)",
            "",
            "## Open questions",
            "- (none)",
            "",
        ])
        target.write_text(body, encoding="utf-8")
        return _pass([
            f"handoff: wrote skeleton at {rel}.",
            "Fill Intent, Decisions, the Ledger (Decisions that were the User's, Assumptions carried, Also changed), Selected surfaces, Baselines, Files/functions, and Open questions, then run `gameright slice handoff` again to validate.",
        ], state="skeleton", path=rel)
    text = target.read_text(encoding="utf-8-sig", errors="replace")
    rel = target.relative_to(root).as_posix() if target.is_relative_to(root) else str(target)
    unfilled = _unfilled_ledger(text)
    if unfilled:
        return _fail([
            f"handoff: {rel} is refused: the Ledger stands unfilled.",
        ] + [f"- missing or unfilled Ledger section: {name}" for name in unfilled]
          + ["Fill each named section; a handoff without its Ledger filled does not validate."],
            error="unfilled-handoff", path=rel)
    if "TODO:" in text:
        return _fail([
            f"handoff: {rel} still contains TODO: placeholders outside the Ledger; fill them before saving.",
        ], error="unfilled-handoff", path=rel)
    m_resume = re.search(r"^resume:\s*(.+)$", text, re.M)
    launch = m_resume.group(1).strip() if m_resume else (
        f"gameright slice open {task_id or door or 'survey'} --door {door or 'DOOR'} --prompt-file {rel}")
    return _pass([
        f"handoff: validated {rel}.",
        _stash_survey_edits(root, rel, door),
        f"Launch command for {owner} (do not run from this survey session):",
        f"  {launch}",
        "Stop here; do not implement from the survey session.",
    ], state="validated", path=rel)


def run_from_source(root: Path, source_path: Path) -> Found:
    """Resume from a saved handoff or task file without repeating the survey."""
    if not source_path.is_file():
        return _fail([f"slice start: handoff/task file not found: {source_path}"], error="missing-handoff")
    text = source_path.read_text(encoding="utf-8-sig", errors="replace")
    rel = source_path.relative_to(root).as_posix() if source_path.is_relative_to(root) else str(source_path)
    lines = [
        f"HANDOFF from {rel}",
        "Do not repeat the survey. Existing design answers stand unless new evidence changes them.",
        "",
    ]
    for ln in text.splitlines()[:40]:
        if ln.strip():
            lines.append(ln)
    lines.append("")
    lines.extend(slicemsg.start_card_lines(root, mode="handoff"))
    return _pass(lines, state="handoff-resumed", path=rel)


def run_unit_done(root: Path, task_id: str, unit: str) -> Found:
    """Advance units:/done: progress in a task file."""
    if not task_id:
        return _fail(["slice start --unit-done requires --task ID."], error="no-task")
    target = _task_path(root, task_id)
    if not target.is_file():
        return _fail([f"slice start --unit-done: task file not found: {target}"], error="missing-task")
    text = target.read_text(encoding="utf-8-sig", errors="replace")
    m_units = re.search(r"^units:\s*\[(.*?)\]\s*$", text, re.M)
    m_done = re.search(r"^done:\s*\[(.*?)\]\s*$", text, re.M)
    if not m_units or not m_done:
        return _fail([f"slice start --unit-done: {target.name} must declare units: [...] and done: [...]."], error="no-unit-queue")
    units = [u.strip().strip('"').strip("'") for u in m_units.group(1).split(",") if u.strip()]
    done = [u.strip().strip('"').strip("'") for u in m_done.group(1).split(",") if u.strip()]
    remaining = [u for u in units if u not in done]
    completed = unit.strip() if unit.strip() else (remaining[0] if remaining else "")
    if not completed:
        return _pass([f"unit-done: all {len(units)} unit(s) in {target.name} are already complete."], remaining=0)
    if completed not in done:
        done.append(completed)
    new_done_line = "done: [" + ", ".join(done) + "]"
    new_text = text[:m_done.start()] + new_done_line + text[m_done.end():]
    target.write_text(new_text, encoding="utf-8")
    left = [u for u in units if u not in done]
    lines = [f"unit-done: marked {completed} complete in {target.name} ({len(done)}/{len(units)} done)."]
    if left:
        lines.append("Remaining units: " + ", ".join(left))
        lines.append("For the next unit in this session: run `gameright slice plan --refresh --clean`, close the seed, and write the Approach before editing.")
    else:
        lines.append("All units in this task are complete.")
    lines += _compact_after_unit_done(target)
    return _pass(lines, completed=completed, remaining=len(left))


def _compact_after_unit_done(target: Path) -> list[str]:
    """The demo's unit-done ran the task compaction pass; do the same
    when the doc toolset is installed."""
    try:
        from gameright.doc.taskcompact import compact_file, report
    except ImportError:
        return []
    old, new, _written = compact_file(target, dry=False)
    return report(target.name, old, new, dry=False)[:1]
