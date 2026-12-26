from __future__ import annotations
import importlib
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
from ..flowsteps import _input_lines, _inputs_summary, _resolve_input
from ..found import _clip, _git, _rel, git_stand_down


VERDICTS_NAME = "verdicts.md"


PROVE_IMPLS = ("prove-cases", "prove-umbrella")


def _prove_toolset() -> tuple[dict | None, str]:
    """(modules, problem): #545's machinery, lazily — the
    prove toolset is an optional install beside core, never
    a hard dependency. The mapping names the pieces the
    binding consumes; an install without the toolset gives
    the plain-words problem the failed step records."""
    try:
        caserunner = importlib.import_module("gameright.prove.caserunner")
        caseledger = importlib.import_module("gameright.prove.caseledger")
        casederive = importlib.import_module("gameright.prove.casederive")
        casecoverage = importlib.import_module("gameright.prove.casecoverage")
        ruleset = importlib.import_module("gameright.prove.ruleset")
        diffprove = importlib.import_module("gameright.prove.diffprove")
    except ImportError:
        return None, (
            "the prove step binds to the gameright-prove "
            "toolset (its case runner, verdict ledger and "
            "coverage read), which is not installed for "
            "this Python — the step did not run"
        )
    return {
        "plan_cases": caserunner.plan_cases,
        "execute_cases": caserunner.execute_cases,
        "read_ledger": caseledger.read_ledger,
        "latest_by_case": caseledger.latest_by_case,
        "ledger_file": caseledger.PROVE_LEDGER_FILE,
        "case_universe": casederive.case_universe,
        "prove_coverage": casecoverage.prove_coverage,
        "prove_ruleset": ruleset.prove_ruleset,
        "prove_diff": diffprove.prove_diff,
    }, ""


def _step_entry_in(record: dict, name: str) -> dict | None:
    """A step's standing entry in the record — its
    highest-attempt entry (flowrun's selection, shared
    with the step runners)."""
    return _standing_entry(record, name)


def _refusal(lines: list[str], fields: dict) -> tuple[str, list[str], dict, None]:
    return "FAIL", lines, fields, None


def _fail_step(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    problem: str,
    inputs: dict | None = None,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    """Record a failed prove step and render it: a step
    that cannot complete is a failed step in the record —
    never a fabricated verdicts artefact, never a silent
    pass."""
    extra = {"inputs": _inputs_summary(inputs)} if inputs else None
    _set_entry(
        record,
        _step_entry(
            step, step["impl"], "failed", moment, problem, None,
            extra, attempt=attempt,
        ),
    )
    write_problem = _write_record(root, record)
    lines = [
        "flow prove: FAIL — the prove step could not "
        f"complete (run {record['run']}, tree {root})",
        f"  prove — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "step; no verdicts were fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"], "step": "prove",
        "error": "step-incomplete",
    }, record


def _coverage_state(tools: dict, root: Path) -> tuple[str, dict]:
    """(line, zeros): the coverage read's four zeros after
    the run, in one line — or the read's own plain
    statement when the coverage cannot be read (its fields
    name the unverified reason, and the artefact carries
    that instead of invented zeros)."""
    found = tools["prove_coverage"](root)
    fields = found.fields
    if "unverified" in fields or "uncovered" not in fields:
        reason = fields.get("unverified") or found.status.lower()
        return f"coverage: unverified ({reason})", {}
    zeros = {
        "uncovered": fields["uncovered"],
        "unrouted": fields["unrouted"],
        "unproved": fields["unproved"],
        "unreached": fields["shot_unreached"],
    }
    line = (
        "coverage (four zeros): "
        f"uncovered areas {zeros['uncovered']}, "
        f"unrouted cases {zeros['unrouted']}, "
        f"unproved cases {zeros['unproved']}, "
        f"unreached shot states {zeros['unreached']}"
    )
    return line, zeros


def _verdicts_text(
    record: dict,
    binding: str,
    change_line: str,
    case_lines: list[str],
    coverage_line: str,
    outcome: str,
    attempt: int = 1,
) -> str:
    """The verdicts artefact's text: the run's facts — the
    binding that ran, the change selected over, every
    case's verdict as read back from the ledger, the
    coverage state, and the outcome word. No instant and
    no digest stand in the text; those are the record's
    facts. A rerun's artefact names its attempt and what
    it answers, on its face."""
    lines = [
        "# Prove verdicts",
        f"task: {record['task'].strip()}",
        f"binding: {binding}",
    ]
    if attempt >= 2:
        lines.append(
            f"attempt: {attempt} — the corrective edit's "
            "rerun, answering attempt 1's FAIL verdict"
        )
    lines += [
        change_line,
        "",
        *case_lines,
        "",
        coverage_line,
        f"outcome: {outcome}",
    ]
    return "\n".join(lines) + "\n"
