"""prove — selection by address: the work standing at one door.job.

The second selector the umbrella carries (issue #1227),
beside the diff-driven selection in ``diffprove``: the
operator names an address — a ``door.job``, or a bare
``door`` for everything under it — and the checks and cases
whose verdicts carry that address run. The address is the
map's form, the one the skills state and ``gameright look
route`` resolves: it is read against the tree's own
design/routes.yaml, and an address the map does not carry
is refused in plain words before anything runs. The work
at the address is derived from the same join the verdict
lines stamp (doorjoin): a check stands at the address its
verdict carries, a case at the address its covers earn — so
the work a verdict names is the work the address runs, by
construction, not by a second table kept in step by hand.

No change set is read: the addressed checks judge the tree
as it stands (the diff-semantic detectors judge the working
tree, as they do under the umbrella with no range), and the
addressed cases run under the runner's discipline minus
the red-on-main probe, which belongs to a change set's
base. gd-load keeps its --gates switch on top of this
selector, exactly as it does over the ruleset's triggers:
the flag is the operator's say-so for a runtime gate, and
naming the gate's address selects it without switching it
on — an addressed gd-load a run cannot start for want of
--gates is named on the run's face, never silently dropped.

An address that resolves in the map but stands over no
prove work — a door's documentation job, say — runs
nothing and says so: the run is an INFO, never a vacuous
PASS. The ruleset still governs what it governs: an
unusable ruleset refuses the run, a failing check's line
carries its declared classes, and the size checks judge
under the bases the ruleset declares — the same verdicts
the umbrella would give the same work, by whichever
selector it was picked.
"""
from __future__ import annotations

import importlib
from pathlib import Path

from gameright.core.found import Found, _missing_root, read_routes, routes_jobs
from gameright.core.registry import Registry, load_registry

from .casederive import case_universe
from .caserunner import CaseOutcome, execute_cases, outcome_lines
from .catalogs import catalogs_check
from .contracts import contracts_check
from .doorjoin import (
    ROUTES_FILE,
    case_addresses,
    check_addresses,
    routes_jobs_by_door,
    routes_join,
)
from .diffsemantics import diff_claim, diff_drift, diff_stale
from .docssize import docs_size
from .filecap import file_cap
from .floorcheck import floor_check
from .wordban import word_ban
from .loadgraph import load_graph
from .ruleset import PROVE_CHECK_NAMES, PROVE_RULES_FILE, prove_ruleset
from .selftests import _negative_timeout, selftests_run


def _godot_tool(module_name: str, func_name: str):
    """Resolve one Godot-side prove check from the
    ``gameright.godot`` toolset, or None when that toolset
    is not installed — the lazy, optional reach diffprove
    and caseexec each carry in their own hand, so the Godot
    checks never become a hard dependency of this package."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _godot_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the Godot toolset (gameright-godot), which "
            "is not installed for this Python.",
            "The prove group's Godot-side checks live there; install "
            "it to run them from the prove umbrella.",
        ],
        fields={"gameright_godot": "missing"},
    )


def _refusal(address: str, lines: list[str], error: str) -> Found:
    return Found(
        lines=lines,
        status="FAIL",
        fields={"address": address, "checks": 0, "error": error},
    )


def prove_job(
    root: Path,
    address: str,
    *,
    registry: Registry | None = None,
    timeout: int = 120,
    gates: bool = False,
) -> Found:
    """Run the prove work standing at one address.

    ``address`` is a ``door.job`` from the tree's
    design/routes.yaml, or a bare ``door`` for every address
    under it. The checks whose verdicts carry the address
    run in the umbrella's standing order; the cases whose
    verdicts carry it run after them, live ones in universe
    order with exclusive cases last, the rest recorded
    skipped in the ledger like any run's."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if not root.is_dir():
        return _missing_root(root, "an address's work")
    door, dot, job_name = address.partition(".")
    if not door or (dot and (not job_name or "." in job_name)):
        return _refusal(
            address,
            [
                f"{address!r} is not an address: an address is a "
                "door, or a door and its job joined by one dot "
                "(door.job) — the form design/routes.yaml states "
                "and `gameright look route --job` resolves. "
                "Nothing was run.",
            ],
            "malformed-address",
        )
    data, problem = read_routes(root / ROUTES_FILE)
    doors = data.get("doors") if isinstance(data, dict) else None
    if problem or not isinstance(doors, dict):
        return _refusal(
            address,
            [
                "prove: the tree's routes could not be read, so "
                "no address stands in it; no work was run.",
                f"FAIL\t{problem or 'design/routes.yaml carries no doors mapping'}",
            ],
            "routes-unusable",
        )
    spec = doors.get(door)
    if not isinstance(spec, dict):
        return _refusal(
            address,
            [
                f"no door named {door!r} stands in the tree's "
                "routes (design/routes.yaml) — the doors are: "
                f"{', '.join(doors)}. Nothing was run.",
            ],
            "no-such-door",
        )
    jobs, jobs_problem = routes_jobs(spec)
    if jobs_problem:
        return _refusal(
            address,
            [
                f"the {door!r} door's jobs could not be read: "
                f"{jobs_problem}. Nothing was run.",
            ],
            "jobs-unusable",
        )
    if job_name and job_name not in jobs:
        standing = (
            f"its jobs are: {', '.join(jobs)}"
            if jobs
            else "it states no jobs"
        )
        return _refusal(
            address,
            [
                f"no job named {job_name!r} stands under the "
                f"{door!r} door in the tree's routes — {standing}. "
                "Nothing was run.",
            ],
            "no-such-job",
        )

    rules, rules_problem = prove_ruleset(root)
    if rules_problem:
        return _refusal(
            address,
            [
                "prove: the tree's prove ruleset could not be "
                "used; no work was run.",
                f"FAIL\t{rules_problem}",
            ],
            "prove-rules-unusable",
        )
    universe, _declared, cases_problem = case_universe(root)
    if cases_problem:
        return _refusal(
            address,
            [
                "prove: the tree's prove cases could not be "
                "used; no work was run.",
                f"FAIL\t{cases_problem}",
            ],
            "prove-cases-unusable",
        )

    def _at(stamp: str) -> bool:
        if job_name:
            return stamp == address
        return stamp == door or stamp.startswith(door + ".")

    join = routes_join(root)
    jobs_by_door = routes_jobs_by_door(root)
    addresses_by_check = check_addresses(join, jobs_by_door)
    selected = [
        name
        for name in PROVE_CHECK_NAMES
        if any(_at(stamp) for stamp in addresses_by_check.get(name, ()))
    ]
    cases = list(universe) if universe is not None else []
    addresses_by_case = {
        case.id: case_addresses(case, join, jobs_by_door) for case in cases
    }
    addressed = [
        case
        for case in cases
        if any(_at(stamp) for stamp in addresses_by_case[case.id])
    ]

    registry = registry if registry is not None else load_registry()

    def _base_for(name: str) -> str | None:
        if rules is not None:
            return rules[name]["baseline_base"]
        return None

    def _change_for(name: str) -> str | None:
        if rules is not None:
            return rules[name]["change_base"]
        return None

    plan: list[tuple[str, Found]] = []
    unrun_gates: list[str] = []
    for name in selected:
        if name == "script-cap":
            script_cap = _godot_tool("gameright.godot.prove", "script_cap")
            if script_cap is None:
                plan.append((name, _godot_missing("script-cap")))
            else:
                kw: dict[str, str] = {}
                if _base_for(name) is not None:
                    kw["baseline_base"] = _base_for(name)
                if _change_for(name) is not None:
                    kw["change_base"] = _change_for(name)
                plan.append((name, script_cap(root, **kw)))
        elif name == "gd-load":
            if not gates:
                unrun_gates.append(name)
                continue
            gd_load = _godot_tool("gameright.godot.gates", "gd_load")
            if gd_load is None:
                plan.append((name, _godot_missing("gd-load")))
            else:
                plan.append(
                    (name, gd_load(root, base=None, timeout=timeout))
                )
        elif name == "file-cap":
            kw = {}
            if _base_for(name) is not None:
                kw["baseline_base"] = _base_for(name)
            if _change_for(name) is not None:
                kw["change_base"] = _change_for(name)
            plan.append((name, file_cap(root, **kw)))
        elif name == "floor-check":
            plan.append((name, floor_check(root)))
        elif name == "word-ban":
            plan.append((name, word_ban(root, None)))
        elif name == "load-graph":
            plan.append((name, load_graph(root)))
        elif name == "docs-size":
            kw = {}
            if _base_for(name) is not None:
                kw["baseline_base"] = _base_for(name)
            if _change_for(name) is not None:
                kw["change_base"] = _change_for(name)
            if rules is None:
                plan.append((name, docs_size(root, **kw)))
            else:
                entry = rules["docs-size"]
                plan.append(
                    (
                        name,
                        docs_size(
                            root,
                            limit=entry["limit"],
                            tiers=entry["tiers"],
                            components=entry["components"],
                            **kw,
                        ),
                    )
                )
        elif name == "contracts":
            plan.append((name, contracts_check(registry)))
        elif name == "catalogs":
            plan.append((name, catalogs_check(root, registry)))
        elif name == "diff-drift":
            plan.append(
                (
                    name,
                    diff_drift(
                        root,
                        range_spec=None,
                        allow=rules["diff-drift"]["allow"]
                        if rules is not None
                        else (),
                    ),
                )
            )
        elif name == "diff-claim":
            plan.append((name, diff_claim(root, range_spec=None)))
        elif name == "diff-stale":
            plan.append((name, diff_stale(root, range_spec=None)))
        elif name == "selftests":
            plan.append((name, selftests_run(root, timeout=timeout)))

    case_outcomes: list[CaseOutcome] = []
    case_problem = ""
    if addressed:
        live = [case for case in addressed if case.state == "live"]
        to_run = [c for c in live if not c.exclusive] + [
            c for c in live if c.exclusive
        ]
        to_record = [case for case in addressed if case.state != "live"]
        case_outcomes, case_problem = execute_cases(
            root,
            to_run,
            to_record,
            registry=registry,
            rules=rules,
            timeout=timeout,
            range_spec=None,
            main_root=None,
        )
        if case_problem and not case_outcomes:
            return _refusal(
                address,
                [
                    "prove: the addressed cases could not be "
                    "run; no case verdicts were recorded.",
                    f"FAIL\t{case_problem}",
                ],
                "case-run-unrecorded",
            )

    gate_note = [
        f"check {name}: not run — the runtime gates need --gates "
        "(the operator's say-so for a runtime gate); naming the "
        "gate's address selects it but does not switch it on"
        for name in unrun_gates
    ]
    if not plan and not case_outcomes:
        lines = [
            f"prove: address {address} resolves in the tree's "
            "routes, but no prove work stands at it — no check's "
            "or case's verdict carries the address, so nothing "
            "was run.",
            *gate_note,
        ]
        return Found(
            lines=lines,
            status="INFO",
            fields={"address": address, "checks": 0, "cases": 0},
        )

    lines = [
        f"prove: address {address} — {len(plan)} check(s) and "
        f"{len(addressed)} case(s) stand at it; no change set read"
    ]
    if rules is not None:
        lines.append(
            f"ruleset: {PROVE_RULES_FILE} — the failure classes "
            "and the size checks' bases are the tree's own; a "
            "failing check's line carries its classes"
        )
    failed = 0
    saw_pass = False
    failed_classes: set[str] = set()
    for name, found in plan:
        parts: list[str] = []
        if rules is not None and found.status == "FAIL" and rules[name]["classes"]:
            parts += rules[name]["classes"]
            failed_classes.update(rules[name]["classes"])
        parts += [
            f"door: {stamp}" for stamp in addresses_by_check.get(name, ())
        ]
        label = f"check {name}: {found.status}"
        if parts:
            label += f" ({', '.join(parts)})"
        lines.append(label)
        if found.status == "FAIL":
            failed += 1
            lines += ["  " + line for line in found.lines]
        elif found.fields.get("gameright_godot") == "missing":
            lines += ["  " + line for line in found.lines]
        elif found.status == "PASS":
            saw_pass = True
    lines += gate_note
    case_failed = 0
    case_skipped = 0
    case_flaky = 0
    case_failed_classes: set[str] = set()
    if addressed:
        ran = [o for o in case_outcomes if o.verdict != "SKIPPED"]
        case_skipped = len(case_outcomes) - len(ran)
        lines.append(
            f"cases: {len(ran)} run, {case_skipped} recorded "
            f"skipped, of {len(addressed)} standing at {address}"
        )
        for outcome in case_outcomes:
            lines += outcome_lines(
                outcome,
                addresses=addresses_by_case.get(outcome.case.id, ()),
            )
            if outcome.mark == "flaky":
                case_flaky += 1
            if outcome.verdict in ("FAIL", "UNRUNNABLE"):
                # Nothing is carried here: no change set's
                # base stands under an address run, so no
                # outcome arrives marked red-on-main.
                case_failed += 1
                if outcome.verdict == "FAIL":
                    case_failed_classes.update(outcome.case.classes)
            elif outcome.verdict == "PASS":
                saw_pass = True
        if case_problem:
            lines.append(
                "cases: the verdicts above could not be recorded "
                f"in the ledger: {case_problem}"
            )
            case_failed += 1
    status = (
        "FAIL" if (failed or case_failed) else ("PASS" if saw_pass else "INFO")
    )
    fields: dict[str, object] = {
        "address": address,
        "checks": len(plan),
        "failed": failed,
    }
    if addressed:
        fields["cases"] = len(addressed)
        fields["cases_run"] = len(case_outcomes) - case_skipped
        fields["cases_failed"] = case_failed
        fields["cases_skipped"] = case_skipped
        if case_flaky:
            fields["cases_flaky"] = case_flaky
    if rules is not None:
        fields["ruleset"] = PROVE_RULES_FILE
    if rules is not None or case_failed_classes:
        fields["failed_classes"] = sorted(failed_classes | case_failed_classes)
    return Found(lines=lines, status=status, fields=fields)
