from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..flowstops import absence_lines, route_lines, stops_read
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from ..statuspacket import _iso
from .apply_experiment import _apply_arms, _apply_experiment, _language_problems
from .coherence import _coherence, _step_word, _text_form
from .parse_declaration import parse_declaration


def _plan_lines(plan: list[dict]) -> list[str]:
    lines: list[str] = []
    for entry in plan:
        step = entry["step"]
        if entry["skipped"]:
            line = f"  {step['name']} — SKIPPED (enabled: false): does not run"
            if step["why"]:
                line += f" — why: {step['why']}"
            if step["produces"]:
                line += (
                    f"; its produces ({', '.join(step['produces'])}) "
                    "stand as recorded absences for the steps that need them"
                )
            lines.append(line)
            continue
        needs = (
            ", ".join(
                f"{artefact} ({source})"
                for artefact, source in entry["sources"].items()
            )
            if entry["sources"]
            else "nothing"
        )
        produces = ", ".join(step["produces"]) if step["produces"] else "nothing"
        line = (
            f"  {step['name']} — {_step_word(step)} — needs: {needs} "
            f"— produces: {produces}"
        )
        if entry.get("text_form"):
            line += f" — text served: {entry['text_form']}"
        lines.append(line)
    return lines


def _stops_lines(routes: dict | None, steps: list[dict]) -> list[str]:
    """The stop half rendered for the read's face: the
    standing table's rows when a table stands, the named
    absence when none does."""
    if routes is None:
        return absence_lines()
    return route_lines(routes, steps)


def _stops_count(routes: dict | None) -> int:
    """The standing table's row count (0 when no table
    stands or none is verified)."""
    if not routes:
        return 0
    return sum(len(rows) for rows in routes.values())


def read_flow(
    declaration: Path,
    root: Path,
    moment: datetime | None = None,
    experiment: tuple[str, dict] | None = None,
) -> tuple[Found, dict]:
    """(found, detail) for one flow declaration: the coherence
    read both flow commands render. detail carries the parsed
    steps, the plan, and every problem, for the tests and the
    second view. ``experiment`` is (shown path, variant
    overrides, arm selections) from a parsed experiment
    descriptor — the arm selections may ride as a third
    element or be absent — applied over the declaration
    before the language and coherence reads."""
    moment = moment or datetime.now(timezone.utc)
    shown = _clip(str(declaration), 160)
    try:
        text = declaration.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        lines = [
            f"flow check refused — the declaration at {shown} "
            "could not be read as UTF-8 text, so no pipeline "
            "stands verified on this run."
        ]
        fields = {
            "state": "unverified", "steps": 0, "enabled": 0,
            "skipped": 0, "project": 0, "stops": 0,
            "declaration": shown,
            "error": "declaration-unreadable",
        }
        return Found(lines=lines, status="FAIL", fields=fields), {
            "steps": [], "plan": [], "problems": ["the declaration cannot be read"],
            "experiment": [], "routes": None,
        }
    steps, problems, seeds = parse_declaration(text)
    plan: list[dict] = []
    exp_lines: list[str] = []
    routes: dict | None = None
    if steps is not None:
        if experiment is not None:
            arms = experiment[2] if len(experiment) > 2 else {}
            arm_problems, arm_lines = _apply_arms(steps, arms)
            exp_problems, applied = _apply_experiment(steps, experiment[1])
            problems = problems + arm_problems + exp_problems
            applied = arm_lines + applied
            if applied and not arm_problems and not exp_problems:
                exp_lines = [
                    f"experiment: {experiment[0]} — "
                    "selections applied over the declaration:",
                    *applied,
                ]
        problems = problems + _language_problems(root, steps)
        coherence_problems, plan = _coherence(steps, seeds)
        problems = problems + coherence_problems
        # The standing table, read back for the render: the
        # parse already judged it over the declared steps,
        # and an experiment selection cannot change a step's
        # outcomes, so this read carries the same table.
        routes, _table_problems = stops_read(text, steps)
    if problems:
        lines = [
            "flow check refused — the declaration at "
            f"{shown} is defective, and a defective declaration "
            "runs nothing:"
        ]
        lines.extend(f"- {problem}" for problem in problems)
        fields = {
            "state": "defective", "steps": len(steps or []),
            "enabled": 0, "skipped": 0, "project": 0, "stops": 0,
            "declaration": shown, "error": "defective-declaration",
        }
        if experiment is not None:
            fields["experiment"] = experiment[0]
            fields["arms"] = len(experiment[2]) if len(experiment) > 2 else 0
        return Found(lines=lines, status="FAIL", fields=fields), {
            "steps": steps or [], "plan": plan, "problems": problems,
            "experiment": exp_lines, "routes": routes,
        }
    from .. import skillsettings

    toggle_values = skillsettings.flow_toggle_values(steps or [])
    binding_values = skillsettings.flow_binding_values(steps or [])
    for entry in plan:
        if not entry["skipped"]:
            entry["text_form"] = _text_form(
                root, entry["step"], toggle_values, binding_values)
    enabled = sum(1 for entry in plan if not entry["skipped"])
    skipped = len(plan) - enabled
    project = sum(1 for step in steps or [] if step["owner"] == "project")
    lines = [
        f"flow check: PASS — {len(plan)} step(s) declared "
        f"({len(plan) - project} harness, {project} project), "
        f"{enabled} enabled, {skipped} skipped "
        f"(declaration {shown}, tree {root})",
        *_plan_lines(plan),
        *_stops_lines(routes, steps or []),
        *exp_lines,
        "provenance: the declaration read fresh from "
        f"{shown} at {_iso(moment)}; the check ran no step "
        "and wrote nothing.",
    ]
    fields = {
        "state": "coherent", "steps": len(plan), "enabled": enabled,
        "skipped": skipped, "project": project,
        "stops": _stops_count(routes), "declaration": shown,
    }
    if experiment is not None:
        fields["experiment"] = experiment[0]
        fields["variants"] = len(experiment[1])
        fields["arms"] = len(experiment[2]) if len(experiment) > 2 else 0
    return Found(lines=lines, status="PASS", fields=fields), {
        "steps": steps, "plan": plan, "problems": [],
        "experiment": exp_lines, "routes": routes,
    }
