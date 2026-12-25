"""Survey handoff, --from-task/--from-handoff, --unit-done, and --failed modes for gameright slice start."""
from __future__ import annotations

import re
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


def run_handoff(root: Path, task_id: str, door: str) -> Found:
    """First call creates a survey handoff skeleton; second call validates and prints owner launch command."""
    owner = configured_owner(root)
    target = _task_path(root, task_id) if task_id else (root / "_logs" / "handoff" / f"{door or 'survey'}.md")
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        addr = door or "DOOR"
        task_flag = f" --task {task_id}" if task_id else f" --from-handoff {target.relative_to(root).as_posix()}"
        body = "\n".join([
            f"# Survey handoff: {task_id or addr}",
            "",
            f"door: {addr}",
            "units: []",
            "done: []",
            f"resume: gameright slice open {task_id or addr} --door {addr}{task_flag}",
            "",
            "## Intent",
            "TODO: state the intended outcome in one measurable line.",
            "",
            "## Decisions",
            f"- TODO: record settled design answers from {owner}.",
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
        rel = target.relative_to(root).as_posix() if target.is_relative_to(root) else str(target)
        return _pass([
            f"handoff: wrote skeleton at {rel}.",
            "Fill Intent, Decisions, Selected surfaces, Baselines, Files/functions, and Open questions, then run `gameright slice start --handoff` again to validate.",
        ], state="skeleton", path=rel)
    text = target.read_text(encoding="utf-8-sig", errors="replace")
    rel = target.relative_to(root).as_posix() if target.is_relative_to(root) else str(target)
    if "TODO:" in text:
        return _fail([
            f"handoff: {rel} still contains TODO: placeholders; fill them before saving.",
        ], error="unfilled-handoff", path=rel)
    m_resume = re.search(r"^resume:\s*(.+)$", text, re.M)
    launch = m_resume.group(1).strip() if m_resume else f"gameright slice open --door {door or 'DOOR'}"
    return _pass([
        f"handoff: validated {rel}.",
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
