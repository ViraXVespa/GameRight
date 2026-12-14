"""prove case runner — selection, the ledger write, the
run surfaces (issue #545, slice S2).

Selection is the case's own route over the umbrella's
change set: a `when` pattern matching a changed path, or a
`when_status` trigger the change set carries (a deletion
or rename a path pattern cannot see). Run order is
declaration order with `exclusive` cases serialized last
(the demo's Godot rule, generalized); per-case execution
and judging live in ``caseexec``. Every outcome — run,
skipped, unrunnable — is appended to the verdict ledger
(``caseledger``) under the judging install's name: the
runner refuses before anything runs when no judge can be
named, because a verdict that cannot name the install
that produced it is not a verdict (the judging-installs
gate, #515/#516). Skipped and disabled cases whose route
fires are recorded as SKIPPED with their reason, never
run; cases whose route does not fire are not in the run
and are not recorded.

``run_one_case`` is the `--case <id>` surface: one named
case, run alone whatever the change set selects — the
GUIP Verify discipline (cheapest check, one edit, one
rerun; #552's P step binds here).

Since slice S4 the runner works over the case universe
(``casederive.case_universe``): declared cases plus the
ones derivation reads off the tree's registries, under the
same selection, judging and ledger discipline — a derived
case's row names its origin, and a FAIL row records the
failure classes its verdict carried.
"""
from __future__ import annotations

import fnmatch
from pathlib import Path

from gameright.core.found import Found, _git
from gameright.core.judge import Judge, judge_for
from gameright.core.registry import Registry, load_registry

from .casederive import case_universe
from .caseexec import CaseOutcome, execute_case
from .caseledger import (
    PROVE_LEDGER_FILE,
    LedgerRow,
    append_rows,
    case_fingerprint,
    now_stamp,
)
from .cases import Case
from .ruleset import prove_ruleset
from .selftests import _negative_timeout


def changed_statuses(root: Path, range_spec: str | None) -> set[str]:
    """The git-status letters a change set carries (D, R,
    …), read from the same diff the umbrella selects over:
    the range when given, else the working tree against
    HEAD. An unreadable diff carries no triggers."""
    code, out, _err = _git(root, "diff", "--name-status", range_spec or "HEAD")
    if code != 0:
        return set()
    return {
        line.split("\t", 1)[0].strip()[:1].upper()
        for line in out.splitlines()
        if line.strip()
    }


def _route_fires(case: Case, changed: list[str], statuses: set[str]) -> bool:
    if any(
        fnmatch.fnmatchcase(path, pattern)
        for path in changed
        for pattern in case.when
    ):
        return True
    return any(trigger in statuses for trigger in case.when_status)


def plan_cases(
    cases: list[Case], changed: list[str], statuses: set[str]
) -> tuple[list[Case], list[Case]]:
    """(to run, to record skipped): the declared cases
    whose route fires over this change set — live ones in
    run order (declaration order, exclusive cases last),
    and the skipped/disabled ones, whose standing the
    ledger records without running them."""
    fired = [case for case in cases if _route_fires(case, changed, statuses)]
    live = [case for case in fired if case.state == "live"]
    ordered = [c for c in live if not c.exclusive] + [
        c for c in live if c.exclusive
    ]
    return ordered, [case for case in fired if case.state != "live"]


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
) -> tuple[list[CaseOutcome], str]:
    """Run to_run in order, record to_record as skipped,
    and append every outcome to the ledger under the
    judging install's name. (outcomes, problem): a problem
    means the verdicts stand unrecorded — the judge could
    not be named (nothing ran, nothing written) or the
    ledger could not be written (the outcomes still say
    what ran)."""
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
        outcomes.append(
            execute_case(
                root, case, fingerprint, registry=registry,
                rules=rules, timeout=timeout, range_spec=range_spec,
            )
        )
    for case in to_record:
        fingerprint, _problem = case_fingerprint(root, case)
        reason = case.skip or "disabled (enabled: false)"
        outcomes.append(CaseOutcome(case, "SKIPPED", reason, fingerprint))
    stamp = now_stamp()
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
        )
        for outcome in outcomes
    ]
    return outcomes, append_rows(root, rows)


def outcome_lines(outcome: CaseOutcome) -> list[str]:
    """One outcome's lines on a run's face: the verdict,
    its failure classes where the case declares them, the
    judge's evidence line, and — for a failure or an
    unrunnable — the run's bounded output tail."""
    case = outcome.case
    line = f"case {case.id}: {outcome.verdict}"
    if outcome.verdict == "FAIL" and case.classes:
        line += f" ({', '.join(case.classes)})"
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


def run_one_case(
    root: Path,
    case_id: str,
    *,
    registry: Registry | None = None,
    timeout: int = 120,
    judge: Judge | None = None,
) -> Found:
    """`prove prove --case <id>`: one named case, run
    alone whatever the change set selects, its verdict
    recorded in the ledger like any run's."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    cases, _declared, problem = case_universe(root)
    if problem:
        return Found(
            lines=[
                "prove: the tree's prove cases could not be used; "
                "no case was run.",
                f"FAIL\t{problem}",
            ],
            status="FAIL",
            fields={"case": case_id, "error": "prove-cases-unusable"},
        )
    if cases is None:
        return Found(
            lines=[
                "this tree declares no prove cases "
                "(design/prove_cases.yaml) and derives none "
                "from the shot flows on disk — there is no case "
                f"{case_id!r} to run."
            ],
            status="FAIL",
            fields={"case": case_id, "error": "no-declaration"},
        )
    named = [case for case in cases if case.id == case_id]
    if not named:
        return Found(
            lines=[
                f"no case named {case_id!r} in the tree's "
                "case universe — the cases are: "
                f"{', '.join(case.id for case in cases)}"
            ],
            status="FAIL",
            fields={"case": case_id, "error": "no-such-case"},
        )
    case = named[0]
    rules, rules_problem = prove_ruleset(root)
    if rules_problem:
        return Found(
            lines=[
                "prove: the tree's prove ruleset could not be "
                "used; no case was run.",
                f"FAIL\t{rules_problem}",
            ],
            status="FAIL",
            fields={"case": case_id, "error": "prove-rules-unusable"},
        )
    if case.state != "live":
        outcomes, problem = execute_cases(
            root, [], [case], registry=registry, timeout=timeout, judge=judge
        )
    else:
        outcomes, problem = execute_cases(
            root, [case], [], registry=registry, rules=rules,
            timeout=timeout, judge=judge,
        )
    if problem and not outcomes:
        return Found(
            lines=[f"prove --case {case_id}: {problem}"],
            status="FAIL",
            fields={"case": case_id, "error": "case-run-unrecorded"},
        )
    outcome = outcomes[0]
    lines = outcome_lines(outcome)
    if problem:
        lines.append(
            f"the verdict could not be recorded: {problem} — "
            "it stands on this output only, not in the ledger"
        )
    else:
        lines.append(f"recorded in the verdict ledger ({PROVE_LEDGER_FILE})")
    status = (
        "PASS" if outcome.verdict == "PASS"
        else "INFO" if outcome.verdict == "SKIPPED"
        else "FAIL"
    )
    fields = {
        "case": case_id,
        "verdict": outcome.verdict,
        "fingerprint": outcome.fingerprint,
        "ledger": PROVE_LEDGER_FILE,
        "origin": case.origin,
    }
    if outcome.verdict == "FAIL" and case.classes:
        fields["classes"] = list(case.classes)
    if problem:
        fields["error"] = "case-run-unrecorded"
    return Found(lines=lines, status=status, fields=fields)
