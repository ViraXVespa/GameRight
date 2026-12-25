from __future__ import annotations
import fnmatch
from pathlib import Path
from gameright.core.found import Found, _git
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
    if "*" in case.when:
        # The always class: a route carrying the bare `*`
        # pattern matches everything a change set could
        # carry, so it fires on every change set — the
        # empty one included, where no path stands for a
        # pattern to match.
        return True
    if any(
        fnmatch.fnmatchcase(path, pattern)
        for path in changed
        for pattern in case.when
    ):
        return True
    return any(trigger in statuses for trigger in case.when_status)


def plan_cases(
    cases: list[Case],
    changed: list[str],
    statuses: set[str],
    *,
    reached: set[str] | frozenset[str] = frozenset(),
) -> tuple[list[Case], list[Case]]:
    """(to run, to record skipped): the declared cases
    selected over this change set — whose route fires,
    whose route is the always class, or whom the code
    map reaches (``reached``: the reached cases' ids,
    derived by the caller from the map over the same
    change set, casereach) — live ones in
    run order (declaration order, exclusive cases last),
    and the skipped/disabled ones, whose standing the
    ledger records without running them."""
    fired = [
        case
        for case in cases
        if _route_fires(case, changed, statuses) or case.id in reached
    ]
    live = [case for case in fired if case.state == "live"]
    ordered = [c for c in live if not c.exclusive] + [
        c for c in live if c.exclusive
    ]
    return ordered, [case for case in fired if case.state != "live"]


def _failure_discipline(
    root: Path,
    outcome: CaseOutcome,
    *,
    registry: Registry,
    rules: dict | None,
    timeout: int,
    range_spec: str | None,
    main_root: Path | None,
) -> CaseOutcome:
    """The run discipline over one failure (issue #747):
    one identical rerun — the same case, the same
    fingerprint, the same tree — and, where the caller
    supplies the change set's base tree, the red-on-main
    probe against it. A pass on the rerun replaces the
    outcome, marked flaky: its detail and output are the
    rerun's own (the evidence of the verdict the row
    records), and its seconds carry both attempts. A
    failure standing the rerun is probed at the base
    where a base stands: the case executed there under
    its base fingerprint, and a failure there too marks
    the outcome red-on-main — carried by the run, its
    verdict standing FAIL. A probe that cannot be taken
    (no base, an unfingerprintable case at the base, a
    run that cannot start there) carries nothing: the
    failure stands taxed, exactly as it did before the
    discipline — a carry is earned by a base failure,
    never inferred from a probe that did not run."""
    case = outcome.case
    rerun = execute_case(
        root, case, outcome.fingerprint, registry=registry,
        rules=rules, timeout=timeout, range_spec=range_spec,
    )
    seconds = outcome.seconds + rerun.seconds
    if rerun.verdict == "PASS":
        return CaseOutcome(
            case, "PASS", rerun.detail, outcome.fingerprint,
            seconds, rerun.output, mark="flaky",
        )
    if main_root is not None:
        base_fingerprint, problem = case_fingerprint(main_root, case)
        if not problem:
            probe = execute_case(
                main_root, case, base_fingerprint, registry=registry,
                rules=rules, timeout=timeout, range_spec=range_spec,
            )
            if probe.verdict == "FAIL":
                return CaseOutcome(
                    case, "FAIL", outcome.detail, outcome.fingerprint,
                    seconds, outcome.output, mark="red-on-main",
                )
    return outcome
