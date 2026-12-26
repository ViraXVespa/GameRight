from __future__ import annotations
from .. import __version__, deps, scenarioprofile
from ..found import _git, _missing_root, _root, code_roots
from .inputs import NOTES_REL, closing_excluded
from .block import _healthy, _render_states, parse_block, step_states, write_block
from .run import _run_closing, _run_owed_steps


def proof(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup proof``."""
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "setup proof")
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    check = bool(getattr(args, "check", False))
    record_flag = bool(getattr(args, "record", False))
    run_flag = bool(getattr(args, "run", False))
    if check and record_flag and not run_flag:
        ctx.out.line(
            "setup proof: --check and --record are the two halves "
            "and do not combine — --check reads the record and "
            "runs nothing; --record runs the owed steps and "
            "rewrites it. Name one."
        )
        return "FAIL", {"error": "check-and-record"}
    if run_flag and (check or record_flag):
        ctx.out.line(
            "setup proof: --run is the closing run whole and "
            "does not combine with --check or --record — "
            "--check reads the record and runs nothing; "
            "--record runs the owed recorded steps only; "
            "--run runs the set. Name one."
        )
        return "FAIL", {"error": "run-combines"}
    scenario_name, scenario_problem = scenarioprofile.recorded_scenario(root)
    if scenario_problem:
        ctx.out.line(scenario_problem)
        return "FAIL", {"error": "scenario-unreadable"}
    excluded = closing_excluded(scenario_name)
    notes_path = root / NOTES_REL
    text = notes_path.read_text(encoding="utf-8") if notes_path.is_file() else ""
    record = parse_block(text) if text else None
    states = step_states(root, ctx.registry, record)

    if run_flag:
        return _run_closing(
            ctx, root, states, record, excluded, scenario_name
        )

    if not record_flag:
        lines = _render_states(states, record, excluded, scenario_name)
        owed = [s for s in states if s["state"] in ("STALE", "FAILED", "UNRECORDED")]
        fields = {
            "scenario": scenario_name or "none",
            "proved": sum(1 for s in states if s["state"] == "PROVED"),
            "stale": sum(1 for s in states if s["state"] == "STALE"),
            "failed": sum(1 for s in states if s["state"] == "FAILED"),
            "unrecorded": sum(1 for s in states if s["state"] == "UNRECORDED"),
        }
        if owed:
            lines.append(
                "Returning sessions re-run only the steps named "
                "STALE, FAILED or UNRECORDED above — "
                "`gameright setup proof --record` runs exactly "
                "those and rewrites the record."
            )
        ctx.out.extend(lines)
        return ("INFO" if owed else "PASS"), fields

    # --record: run the owed steps through the CLI itself
    # (the starter's path), never a PROVED one.
    owed = [s for s in states if s["state"] in ("STALE", "FAILED", "UNRECORDED")]
    if not owed:
        ctx.out.line(
            "Nothing was owed: every recorded step stands "
            "PROVED, so no check ran and the record was "
            "left untouched — nothing was re-proved."
        )
        return "PASS", {"ran": 0, "scenario": scenario_name or "none"}
    ran, new_steps, instant = _run_owed_steps(ctx, root, owed, record)
    lines = [
        f"- {step}: ran — {verdict} (exit {code})"
        for step, verdict, code in ran
    ]
    write_block(notes_path, {
        "version": __version__,
        "recorded": instant,
        "steps": new_steps,
    }, excluded)
    lines.append(
        f"Proof record rewritten in {NOTES_REL}: {len(ran)} "
        "step(s) ran; the PROVED steps were not re-run."
    )
    unhealthy = [s for s, v, _c in ran if not _healthy(v)]
    if unhealthy:
        lines.append(
            "Recorded verdicts that are not healthy, and so "
            "will be re-run next session rather than skipped: "
            + ", ".join(unhealthy) + "."
        )
    ctx.out.extend(lines)
    return ("INFO" if unhealthy else "PASS"), {
        "ran": len(ran), "scenario": scenario_name or "none",
    }
