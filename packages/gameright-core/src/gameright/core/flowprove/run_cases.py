from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_artefact_name,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _set_entry,
    _standing_entry,
    _step_entry,
    _task,
    _write_record,
    new_run_id,
    read_record,
    run_dir,
)
from ..statuslanding import LANDING_REL, run_landing_check
from ..statuspacket import (
    DEFAULT_REQUESTER,
    _iso,
    load_config,
    resolve_watch,
)
from ..statusreport import _resolve
from .verdicts_name import _coverage_state, _fail_step
from .finish import _finish


def _run_cases(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    tools: dict,
    *,
    registry,
    judge,
    timeout: int,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    universe, _declared, problem = tools["case_universe"](root)
    if problem:
        return _fail_step(
            root, record, step, moment,
            f"the tree's prove cases could not be used: "
            f"{problem} — no case was run",
            inputs, attempt=attempt,
        )
    rules, rules_problem = tools["prove_ruleset"](root)
    if rules_problem:
        return _fail_step(
            root, record, step, moment,
            f"the tree's prove ruleset could not be used: "
            f"{rules_problem} — no case was run",
            inputs, attempt=attempt,
        )
    diff_state = inputs["diff"][0]
    if universe is None:
        coverage_line, zeros = _coverage_state(tools, root)
        return _finish(
            root, record, step, moment, inputs,
            binding="prove-cases",
            change_line=(
                "change: the tree declares no prove cases "
                "and derives none — there was nothing to run"
            ),
            case_lines=[
                "cases: none — the tree declares no prove "
                "cases (design/prove_cases.yaml) and derives "
                "none from the shot flows on disk; the "
                "machinery reports no case universe, and "
                "the step records exactly that"
            ],
            coverage_line=coverage_line, zeros=zeros,
            outcome="UNPROVED",
            counts={"run": 0, "skipped": 0, "cases": 0},
            failed_classes=[],
            attempt=attempt,
        )
    if diff_state == "stands":
        changed, statuses = _diff_change_set(inputs["diff"][1]["text"])
        to_run, to_record = tools["plan_cases"](universe, changed, statuses)
        change_line = (
            f"change: {len(changed)} path(s) read out of "
            "the run's diff artefact — selection by the "
            "change over them"
        )
    else:
        live = [case for case in universe if case.state == "live"]
        to_run = [c for c in live if not c.exclusive] + [
            c for c in live if c.exclusive
        ]
        to_record = [case for case in universe if case.state != "live"]
        why = {
            "none": "the diff stands as a recorded absence "
            "(implement off)",
            "seed": "the diff is seeded by the declaration "
            "— no artefact stands in the record for a seed",
        }.get(
            diff_state,
            "the step's declaration names no diff among "
            "its needs",
        )
        change_line = (
            f"change: none — {why}; the run is a baseline "
            "capture over the unchanged tree: every live "
            "case in the universe runs"
        )
    outcomes, run_problem = tools["execute_cases"](
        root, to_run, to_record,
        registry=registry, rules=rules, timeout=timeout, judge=judge,
    )
    if run_problem:
        return _fail_step(
            root, record, step, moment,
            f"the case run's verdicts stand unrecorded: "
            f"{run_problem} — verdicts that cannot be "
            "recorded are not verdicts, and the step does "
            "not dress them as an outcome",
            inputs, attempt=attempt,
        )
    rows, ledger_problem = tools["read_ledger"](root)
    if outcomes and (ledger_problem or rows is None):
        return _fail_step(
            root, record, step, moment,
            "the verdict ledger could not be read back "
            f"after the run ({ledger_problem or 'no ledger stands'}) "
            "— the step's outcome is read from the ledger, "
            "and an outcome it cannot read back does not stand",
            inputs, attempt=attempt,
        )
    latest = tools["latest_by_case"](rows or [])
    case_lines: list[str] = []
    failed_classes: list[str] = []
    ran = 0
    skipped = 0
    failed = 0
    for outcome in outcomes:
        row = latest.get(outcome.case.id)
        if row is None:
            return _fail_step(
                root, record, step, moment,
                f"case {outcome.case.id!r} ran but stands "
                "with no row in the verdict ledger — the "
                "read-back found no verdict for it, and the "
                "step does not report a verdict the ledger "
                "does not carry",
                inputs, attempt=attempt,
            )
        line = f"case {row.case}: {row.verdict}"
        if row.verdict == "FAIL" and row.classes:
            line += f" ({row.classes})"
            for name in row.classes.split(","):
                if name.strip() and name.strip() not in failed_classes:
                    failed_classes.append(name.strip())
        line += (
            f" — judged by {row.judged_by} "
            f"{row.judge_version} (judge: {row.judge})"
        )
        if row.detail:
            line += f"; {row.detail}"
        case_lines.append(line)
        if row.verdict == "SKIPPED":
            skipped += 1
        else:
            ran += 1
            if row.verdict in ("FAIL", "UNRUNNABLE"):
                failed += 1
    if not case_lines:
        case_lines = [
            "cases: none selected — no case's route fires "
            "over this change, and no skipped case's route "
            "fires either; nothing was judged"
        ]
    coverage_line, zeros = _coverage_state(tools, root)
    outcome = (
        "FAIL" if failed
        else "PASS" if ran
        else "UNPROVED"
    )
    return _finish(
        root, record, step, moment, inputs,
        binding="prove-cases",
        change_line=change_line,
        case_lines=case_lines,
        coverage_line=coverage_line, zeros=zeros,
        outcome=outcome,
        counts={"run": ran, "skipped": skipped, "cases": len(universe)},
        failed_classes=failed_classes,
        attempt=attempt,
    )


def _landing_declaration(root: Path) -> tuple[Path | None, list[str]]:
    """(declaration, problems): the tree's landing
    declaration, resolved exactly as ``status
    landing-check`` resolves its own — the status
    config's ``landing:`` path (the default requester's
    profile layered over the top level), else
    design/landing.yaml standing in the tree. A status
    config that cannot be read gives its problems back:
    the declaration such a config might name cannot be
    ruled out, so the half stands unreadable on the
    caller's record, never absent by default."""
    config, problems = load_config(root)
    if problems:
        return None, problems
    watch = resolve_watch(config, DEFAULT_REQUESTER, None, "", "")
    if watch.landing:
        return _resolve(root, watch.landing), []
    if (root / LANDING_REL).is_file():
        return root / LANDING_REL, []
    return None, []
