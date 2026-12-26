from __future__ import annotations
from pathlib import Path
from .. import __version__, deps, scenarioprofile
from .inputs import EXCLUDED_POSITIONAL, NOTES_REL, excluded_argv, fingerprint
from .block import _healthy, _inputs_text, _now, write_block


def _run_owed_steps(
    ctx, root: Path, owed: list[dict], record: dict | None
) -> tuple[list[tuple[str, str, int]], dict, str]:
    """Run the owed recorded steps through the CLI itself
    (the starter's ``_run_cli`` path) and compose the
    record's new step entries: fresh verdicts and
    fingerprints, computed after the runs over the tree as
    the runs left it; PROVED steps keep the entries they
    already had. The ``--record`` machinery, shared with
    ``--run``'s recorded half. Returns (ran, new_steps,
    instant) — ran is a list of (step id, verdict line,
    exit code); the caller writes the block."""
    from ..starter import _result_line, _run_cli

    new_steps: dict[str, dict] = {}
    if record:
        for step_id, entry in record["steps"].items():
            if "fingerprint" in entry:
                new_steps[step_id] = entry
    ran: list[tuple[str, str, int]] = []
    for state in owed:
        argv = list(state["argv"])
        command = ctx.registry.get(argv[0], argv[1])
        if command is not None and any(a.name == "root" for a in command.args):
            argv = argv + ["--root", str(root)]
        code, out_lines = _run_cli(argv)
        ran.append((state["step"], _result_line(out_lines), code))
    instant = _now()
    ran_by_step = {step: (v, c) for step, v, c in ran}
    for state in owed:
        digest, groups = fingerprint(root, state["key"], ctx.registry)
        verdict, code = ran_by_step[state["step"]]
        new_steps[state["step"]] = {
            "verdict": f"{verdict} (exit {code}) @ {instant}",
            "fingerprint": digest,
            "inputs": _inputs_text(groups),
        }
    return ran, new_steps, instant


def _run_closing(
    ctx,
    root: Path,
    states: list[dict],
    record: dict | None,
    excluded: tuple[tuple[str, str], ...],
    scenario_name: str | None,
) -> tuple[str, dict]:
    """``--run`` (issue #730): the closing set, run whole.
    The recorded steps stand under the record's discipline
    and the never-skipped steps run with the set; every
    verdict prints as rendered and the run closes on the
    set's own verdict."""
    from ..starter import _result_line, _run_cli

    choices = {
        "name": getattr(ctx.args, "name", None),
        "keyword": getattr(ctx.args, "keyword", None),
    }
    known = {(c.group, c.name) for c in ctx.registry.commands()}
    missing = [
        (step_id, arg)
        for step_id, arg in EXCLUDED_POSITIONAL.items()
        if tuple(step_id.split(" ")) in known and not choices[arg]
    ]
    if missing:
        named = "; ".join(
            f"{step_id} takes the session's own choice, named with --{arg}"
            for step_id, arg in missing
        )
        ctx.out.line(
            "setup proof: --run runs the closing set whole, "
            f"and {named} — a fresh name from the tree's own "
            "code, a keyword the session chooses — and the "
            "set does not run in part. Nothing ran and the "
            "record was not touched."
        )
        return "FAIL", {"error": "run-arguments"}

    lines: list[str] = []
    if record is None:
        lines.append(
            "No proof block stands in SETUP_NOTES.md — this "
            "run records the set as it goes."
        )
    if scenario_name is not None:
        lines.append(
            f"Scenario: the {scenario_name} profile is recorded "
            "in SETUP_NOTES.md — the closing set below is that "
            "profile's."
        )

    # The recorded half: owed steps run and are recorded;
    # PROVED steps stand on their recorded verdicts.
    owed = [s for s in states if s["state"] in ("STALE", "FAILED", "UNRECORDED")]
    ran_by_step: dict[str, tuple[str, int]] = {}
    if owed:
        ran, new_steps, instant = _run_owed_steps(ctx, root, owed, record)
        ran_by_step = {step: (v, c) for step, v, c in ran}
        write_block(root / NOTES_REL, {
            "version": __version__,
            "recorded": instant,
            "steps": new_steps,
        }, excluded)
    unhealthy: list[str] = []
    for state in states:
        step = state["step"]
        kind = state["state"]
        if kind == "ABSENT":
            lines.append(
                f"- {step}: ABSENT — this install carries no such "
                "command; the step takes no part"
            )
            continue
        if kind == "PROVED":
            lines.append(
                f"- {step}: PROVED — {state['verdict']} "
                "(inputs unchanged; stood, not re-run)"
            )
            continue
        verdict, code = ran_by_step[step]
        lines.append(f"- {step}: ran — {verdict} (exit {code})")
        if not _healthy(verdict):
            unhealthy.append(step)
    if owed:
        lines.append(
            f"Proof record rewritten in {NOTES_REL}: {len(owed)} "
            "recorded step(s) ran; the PROVED steps were not re-run."
        )
    else:
        lines.append(
            "Every recorded step stands PROVED — none ran, "
            "and the record was left untouched."
        )

    # The never-skipped half: each step the install
    # carries runs now, through the CLI itself.
    excluded_ran = 0
    for step_id, _reason in excluded:
        head = tuple(step_id.split(" "))
        if head not in known:
            lines.append(
                f"- {step_id}: ABSENT — this install carries "
                "no such command; the step takes no part"
            )
            continue
        command = ctx.registry.get(*head)
        argv = excluded_argv(step_id, choices)
        if any(a.name == "root" for a in command.args):
            argv = argv + ["--root", str(root)]
        code, out_lines = _run_cli(argv)
        verdict = _result_line(out_lines)
        excluded_ran += 1
        lines.append(f"- {step_id}: ran — {verdict} (exit {code})")
        if not _healthy(verdict):
            unhealthy.append(step_id)

    fields = {
        "ran": len(ran_by_step),
        "excluded_ran": excluded_ran,
        "failed": ", ".join(unhealthy),
        "scenario": scenario_name or "none",
    }
    if unhealthy:
        lines.append(
            "The closing set does not read proved: "
            + ", ".join(unhealthy)
            + " did not render a healthy verdict — the "
            "adoption is not proved while they stand."
        )
        ctx.out.extend(lines)
        return "FAIL", fields
    lines.append(
        "The closing set reads proved: every step that "
        "took part rendered a healthy verdict, as rendered "
        "above; the steps named ABSENT took no part."
    )
    ctx.out.extend(lines)
    return "PASS", fields
