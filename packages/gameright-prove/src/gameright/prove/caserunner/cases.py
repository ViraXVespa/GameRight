from __future__ import annotations
from pathlib import Path
from gameright.core.judge import Judge, judge_for
from gameright.core.registry import Registry, load_registry
from ..caseexec import CaseOutcome, execute_case
from ..caseledger import (
    PROVE_LEDGER_FILE,
    LedgerRow,
    append_rows,
    case_fingerprint,
    now_stamp,
)
from ..cases import Case
from ..doorjoin import case_addresses, routes_jobs_by_door, routes_join
from .discipline import _failure_discipline


def execute_cases(
    root: Path,
    to_run: list[Case],
    to_record: list[Case],
    *,
    registry: Registry | None = None,
    rules: dict | None = None,
    timeout: int = 120,
    range_spec: str | None = None,
    judge: Judge | None = None,
    main_root: Path | None = None,
) -> tuple[list[CaseOutcome], str]:
    """Run to_run in order, record to_record as skipped,
    and append every outcome to the ledger under the
    judging install's name. (outcomes, problem): a problem
    means the verdicts stand unrecorded — the judge could
    not be named (nothing ran, nothing written) or the
    ledger could not be written (the outcomes still say
    what ran).

    The run discipline (issue #747) stands over the runs:
    a failure is rerun once identically, a pass on the
    rerun recorded marked flaky, and — where ``main_root``
    names the change set's base tree — a failure standing
    the rerun is probed there and marked red-on-main
    when the base fails it too (``_failure_discipline``).
    ``main_root`` is the umbrella's to supply: it alone
    knows the range the base is read from."""
    if judge is None:
        judge = judge_for(__name__)
    if judge is None:
        return [], (
            "the case runner cannot name its judging install "
            "— no installed GameRight distribution carries "
            "its module (gameright.prove.caserunner), so its "
            "verdicts would name no install. Run from an "
            "installed distribution, not a bare source tree "
            "(the judging-installs gate). Nothing was run "
            "and nothing was recorded."
        )
    registry = registry if registry is not None else load_registry()
    outcomes: list[CaseOutcome] = []
    for case in to_run:
        fingerprint, problem = case_fingerprint(root, case)
        if problem:
            outcomes.append(
                CaseOutcome(
                    case, "UNRUNNABLE",
                    f"its fingerprint cannot be taken: {problem}", "",
                )
            )
            continue
        outcome = execute_case(
            root, case, fingerprint, registry=registry,
            rules=rules, timeout=timeout, range_spec=range_spec,
        )
        if outcome.verdict == "FAIL":
            outcome = _failure_discipline(
                root, outcome, registry=registry, rules=rules,
                timeout=timeout, range_spec=range_spec,
                main_root=main_root,
            )
        outcomes.append(outcome)
    for case in to_record:
        fingerprint, _problem = case_fingerprint(root, case)
        reason = case.skip or "disabled (enabled: false)"
        outcomes.append(CaseOutcome(case, "SKIPPED", reason, fingerprint))
    stamp = now_stamp()
    # The rows carry the verdict's address (issue #1227):
    # the join read once here, the same read the run's face
    # stamps from, so the record and the lines name the
    # work identically.
    join = routes_join(root)
    jobs = routes_jobs_by_door(root)
    rows = [
        LedgerRow(
            case=outcome.case.id,
            verdict=outcome.verdict,
            fingerprint=outcome.fingerprint,
            judge=outcome.case.judge,
            judged_by=judge.dist,
            judge_version=judge.version,
            judge_via=judge.via,
            at=stamp,
            detail=outcome.detail,
            classes=(
                ", ".join(outcome.case.classes)
                if outcome.verdict == "FAIL"
                else ""
            ),
            origin=outcome.case.origin,
            mark=outcome.mark,
            address=", ".join(case_addresses(outcome.case, join, jobs)),
        )
        for outcome in outcomes
    ]
    return outcomes, append_rows(root, rows)


def outcome_lines(
    outcome: CaseOutcome, addresses: tuple[str, ...] = ()
) -> list[str]:
    """One outcome's lines on a run's face: the verdict,
    its failure classes where the case declares them and
    the run discipline's mark where it made one (issue
    #747: flaky beside the rerun's pass, red-on-main
    beside the carried failure), the owning address(es)
    the tree's routes join names for the areas the case
    covers (issue #1008's door, at the cases job where the
    door carries one since issue #1227 — the caller reads
    the join, via doorjoin; an ungoverned case carries
    none), the judge's evidence line, and — for a failure
    or an unrunnable — the run's bounded output tail."""
    case = outcome.case
    line = f"case {case.id}: {outcome.verdict}"
    marks: list[str] = []
    if outcome.verdict == "FAIL" and case.classes:
        marks += case.classes
    if outcome.mark == "flaky":
        marks.append("flaky — passed on the identical rerun")
    elif outcome.mark == "red-on-main":
        marks.append("red on main — carried, not taxed")
    marks += [f"door: {address}" for address in addresses]
    if marks:
        line += f" ({', '.join(marks)})"
    if outcome.detail:
        line += f" — {outcome.detail}"
    lines = [line]
    if outcome.verdict in ("FAIL", "UNRUNNABLE") and outcome.output:
        tail = outcome.output[-10:]
        lines.append(
            f"  output (last {len(tail)} of {len(outcome.output)} line(s)):"
        )
        lines += [f"  {text}" for text in tail]
    return lines
