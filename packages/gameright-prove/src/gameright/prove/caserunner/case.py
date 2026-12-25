from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _git
from gameright.core.judge import Judge, judge_for
from gameright.core.registry import Registry, load_registry
from ..casederive import case_universe
from ..caseledger import (
    PROVE_LEDGER_FILE,
    LedgerRow,
    append_rows,
    case_fingerprint,
    now_stamp,
)
from ..doorjoin import case_addresses, routes_jobs_by_door, routes_join
from ..ruleset import prove_ruleset
from ..selftests import _negative_timeout
from .cases import execute_cases, outcome_lines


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
    lines = outcome_lines(
        outcome,
        addresses=case_addresses(
            case, routes_join(root), routes_jobs_by_door(root)
        ),
    )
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
