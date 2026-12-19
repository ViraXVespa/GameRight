"""prove case runner — selection, the ledger write, the
run surfaces (issue #545, slice S2).

Selection is the case's own route over the umbrella's
change set: a `when` pattern matching a changed path, or a
`when_status` trigger the change set carries (a deletion
or rename a path pattern cannot see). Since issue #747
selection has two more sources, the run discipline the
umbrella borrows from Atlas ADE's test stage: the reached
set — the cases the tree's code map reaches from the
change set (``casereach``: a changed path inside an area
a case covers selects the case beside its route) — and
the always class, a case whose route carries the bare
`*` pattern: it fires on every change set, the empty one
included, because a pattern matching everything a change
set could carry is a stated form, not a coincidence of
paths. Run order is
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

The discipline's other half runs over the outcomes
(``_failure_discipline``): a failure is rerun once,
identically — the same case, the same fingerprint, the
same tree — and a pass on the rerun is recorded as the
outcome, marked flaky on its row: the case did not pass
clean, and the record says so rather than dressing the
rerun as a first-try pass. A failure that stands the
rerun is probed, where the caller supplies the change
set's base tree, against that base: a failure there too
is red on main, marked on its row and carried by the
run — the change did not make it, so the change is not
taxed with it — while the row's verdict stands FAIL,
because the case is red and the record does not pretend
otherwise.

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
from .doorjoin import case_addresses, routes_jobs_by_door, routes_join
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
