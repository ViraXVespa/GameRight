"""prove — diff-driven selection over the check families.

The engine behind the ``prove`` umbrella command: pick the
checks a change set needs, run them, one verdict. Split out of
``prove.py`` along the check boundaries (issue #307); semantics
unchanged.
"""
from __future__ import annotations

import contextlib
import fnmatch
import importlib
import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path

from gameright.core.found import (
    Found,
    _git,
    _missing_root,
    default_file_types,
    file_types,
)
from gameright.core.registry import Registry, load_registry

from .casederive import case_universe
from .casereach import code_map_coverage, reached_cases
from .caserunner import (
    CaseOutcome,
    changed_statuses,
    execute_cases,
    outcome_lines,
    plan_cases,
    run_one_case,
)
from .catalogs import catalogs_check
from .contracts import contracts_check
from .doorjoin import (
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
from .ruleset import SIZE_CHECKS, gate_off as gate_off_for, PROVE_RULES_FILE, prove_ruleset
from .selftests import _negative_timeout, selftests_run
from .surfacegate import surface_quiet


# --------------------------------------------------------------------------
# prove — diff-driven selection over the checks above
# --------------------------------------------------------------------------


def _godot_tool(module_name: str, func_name: str):
    """Resolve one Godot-side prove check from the ``gameright.godot``
    toolset, or None when that toolset is not installed.

    The prove group's Godot half (script-cap in ``gameright.godot``'s
    prove module, the runtime gates in its gates module) lives in
    the Godot toolset since step 5; on any install without it this
    returns None and the caller degrades to a plain-words INFO.
    Lazy and optional on purpose: the Godot checks must not become
    a hard dependency of this package."""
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


def _changed_paths(root: Path, range_spec: str | None) -> list[str] | None:
    """Changed paths for a git range, or the working tree when omitted.

    Returns None when git cannot read the range."""
    if range_spec:
        code, out, _err = _git(root, "diff", "--name-only", range_spec)
        if code != 0:
            return None
        return sorted({line for line in out.splitlines() if line.strip()})
    paths: set[str] = set()
    code, out, _err = _git(root, "diff", "--name-only", "HEAD")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    code, out, _err = _git(root, "ls-files", "--others", "--exclude-standard")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    return sorted(paths)


def _base_sha(root: Path, range_spec: str | None) -> str | None:
    """The commit a change set stands on: the merge-base
    for an A...B range, A for an A..B range, the named
    commit for a bare ref, HEAD for the working tree.
    None when git cannot resolve it — the red-on-main
    probe then has no base to stand on and carries
    nothing."""
    if range_spec and "..." in range_spec:
        left, _, right = range_spec.partition("...")
        code, out, _err = _git(
            root, "merge-base", left or "HEAD", right or "HEAD"
        )
    elif range_spec and ".." in range_spec:
        left = range_spec.split("..", 1)[0]
        code, out, _err = _git(root, "rev-parse", left or "HEAD")
    else:
        code, out, _err = _git(root, "rev-parse", range_spec or "HEAD")
    if code != 0:
        return None
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    return lines[0] if lines else None


@contextlib.contextmanager
def _base_tree(root: Path, range_spec: str | None) -> Iterator[Path | None]:
    """A scratch checkout of the change set's base, or
    None when git cannot produce one. A git worktree in
    a temp folder beside the tree — never inside it, so
    the judged tree's own walks never see it — removed
    on exit, its registration pruned with it. A worktree
    rather than an archive export: the red-on-main probe
    (caserunner) runs a still-failing case there, and a
    case's own git reads must answer there as they do in
    any checkout. A base that cannot be checked out
    degrades the probe to the pre-discipline behaviour —
    the failure stands taxed — never the run itself."""
    sha = _base_sha(root, range_spec)
    if sha is None:
        yield None
        return
    scratch = Path(tempfile.mkdtemp(prefix="gameright-prove-base-"))
    target = scratch / "tree"
    code, _out, _err = _git(
        root, "worktree", "add", "--detach", "--quiet", str(target), sha
    )
    if code != 0:
        shutil.rmtree(scratch, ignore_errors=True)
        yield None
        return
    try:
        yield target
    finally:
        _git(root, "worktree", "remove", "--force", str(target))
        _git(root, "worktree", "prune")
        shutil.rmtree(scratch, ignore_errors=True)


def prove_diff(
    root: Path,
    *,
    range_spec: str | None = None,
    timeout: int = 120,
    registry: Registry | None = None,
    gates: bool = False,
    case_id: str | None = None,
    job: str | None = None,
    baseline_base: str | None = None,
    change_base: str | None = None,
    scope_paths: list[str] | None = None,
) -> Found:
    """Select the checks a change set needs, run them, one verdict.

    The selection is the built-in default ruleset unless the tree
    declares its own in design/prove_rules.yaml (issue #277): a
    declared ruleset can disable a check, replace its trigger with
    `when` path patterns, retune the docs-size limit, declare
    docs-size tiers (issue #279), confess diff-drift's allow
    pairs (issue #546), and reclass its failures — and
    a failing check's line then carries its failure classes. A
    tree with no ruleset file gets exactly the long-standing
    selection and output.

    The diff-semantic checks (issue #546) judge the change set
    itself — the demo's DRIFT / CLAIM / STALE detectors,
    generalized: what the diff removed that a file still names,
    a new comment naming a module the diff did not touch, an
    untouched dependent repeating a changed docstring's words.
    They run under the same selection, each carrying its own
    class by default.

    The tree's prove cases (design/prove_cases.yaml,
    issue #545) are the second selection source: the cases
    in the universe — declared, plus the ones derived from
    the tree's registries (slice S4) — whose own route fires
    over the same change set run after the built-in checks,
    in universe order with exclusive cases last, and their
    verdicts land in the tree's verdict ledger, a FAIL
    verdict's failure classes joining the run's aggregate
    beside the ruleset checks' own. With ``case_id``, only
    that one named case runs — no change set is read and no
    built-in check is selected.

    With ``job`` (issue #1227), the selection keys on the
    address instead: the checks and cases whose verdicts
    carry the named ``door.job`` (or every address under a
    bare ``door``) run, and no change set is read — the
    run jobrun performs, dispatched from here so the one
    command carries both selectors. ``case_id`` and
    ``job`` name two different runs; given together they
    are refused, neither performed.

    With ``scope_paths`` (issue #1544), the selection is
    made over those paths alone — the caller's judgment
    about which of the range's paths this run answers
    for — while the range itself stands as the span the
    range-reading checks judge.

    The run discipline (issue #747, the borrowable core of
    Atlas ADE's test stage) stands over the whole
    selection: a ruleset entry's `always` stated form
    puts its check in the tree's always-run set, beside
    the cases whose route is the always class; the code
    map reaches the cases covering the areas the change
    set touches (casereach), beside their routes; a failed
    case is rerun once identically, a pass on the rerun
    recorded marked flaky; and a failure standing the
    rerun is probed in a scratch checkout of the change
    set's base — red there too, it is carried, marked
    red-on-main on its row and counted apart, never in
    the run's failure tally or its classes.

    The baseline-base judgement (issue #828): each baseline
    check the selection runs — script-cap, file-cap,
    docs-size — judges its standing baseline against a ref.
    The ref is the run's own ``baseline_base`` where one is
    given (the generated prove job's flag, say), else the
    check's ruleset entry's declared `baseline-base`, else
    no base judgement stands for that check, exactly as
    before this surface existed.

    The change judgement (issue #873) rides the same
    precedence with ``change_base`` and the ruleset's
    `change-base` declaration: the selected baseline checks
    judge the change set against the baselines as they stand
    at the ref, the working baseline files read only as
    claims, stale reported and never taxed — the judgement
    a pull request's own checks run, where the baselines
    themselves bank at landing.

    A size check whose ruleset entry declares `gate: off`
    (issue #1751) still runs when selected and reports in
    full — the measurement is the record — and its failure
    is carried apart, like a red-on-main case's: named on
    its verdict line as measured-not-blocking, counted in
    no failure tally and no failure class, and standing in
    the run's fields under gate_off. The gate is the
    tree's configuration, read from the same entry the
    standalone commands and the generated CI jobs read,
    so every surface the check gates on agrees."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if not root.is_dir():
        return _missing_root(root, "a change set")
    if case_id is not None and job is not None:
        return Found(
            lines=[
                "--case and --job name two different runs: one "
                "case by its name, or the work standing at one "
                "address. Supply one selector. Nothing was run.",
            ],
            status="FAIL",
            fields={"case": case_id, "address": job, "error": "two-selectors"},
        )
    if job is not None:
        from .jobrun import prove_job

        return prove_job(
            root, job, registry=registry, timeout=timeout, gates=gates
        )
    if case_id is not None:
        return run_one_case(root, case_id, registry=registry, timeout=timeout)
    code, _, _err = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                "Prove reads the change set from git; pass --root with a "
                "repo checkout.",
            ],
            fields={"checks": 0},
        )
    changed = _changed_paths(root, range_spec)
    if changed is None:
        return Found(
            lines=[
                f"git could not read the range {range_spec!r} in {root}.",
                "Pass --range with a range git understands (e.g. "
                "origin/main...HEAD), or omit it for the working tree.",
            ],
            fields={"checks": 0},
        )
    if scope_paths is not None:
        # A scoped run (the re-gate's branch-side judgment, issue
        # #1544): the selection — triggers, case reach, the
        # always-run set's company — is made over the scoped
        # paths alone. The range still stands as the run's span:
        # the checks that read a range read the caller's span,
        # never a wider one the caller did not name.
        keep = set(scope_paths)
        changed = [path for path in changed if path in keep]

    rules, rules_problem = prove_ruleset(root)
    if rules_problem:
        # A ruleset the umbrella cannot read is refused here, in
        # plain words: running the default selection instead would
        # silently override the tree's own declaration, and running
        # a partial read would select checks the tree never chose.
        return Found(
            lines=[
                "prove: the tree's prove ruleset could not be used; "
                "no checks were run.",
                f"FAIL\t{rules_problem}",
            ],
            status="FAIL",
            fields={
                "changed": len(changed),
                "checks": 0,
                "error": "prove-rules-unusable",
            },
        )

    universe, declared, cases_problem = case_universe(root)
    if cases_problem:
        # The cases declaration gets the ruleset's discipline:
        # an unreadable declaration refuses the run in plain
        # words rather than selecting over a partial read.
        return Found(
            lines=[
                "prove: the tree's prove cases could not be used; "
                "no checks were run.",
                f"FAIL\t{cases_problem}",
            ],
            status="FAIL",
            fields={
                "changed": len(changed),
                "checks": 0,
                "error": "prove-cases-unusable",
            },
        )

    def _base_for(name: str) -> str | None:
        if baseline_base is not None:
            return baseline_base
        if rules is not None:
            return rules[name]["baseline_base"]
        return None

    def _change_for(name: str) -> str | None:
        if change_base is not None:
            return change_base
        if rules is not None:
            return rules[name]["change_base"]
        return None

    registry = registry if registry is not None else load_registry()
    has_gd = any(path.endswith(".gd") for path in changed)
    has_docs = any(
        path.startswith("design/") or path.endswith(".md") for path in changed
    )
    has_py = any(path.endswith(".py") for path in changed)
    # file-cap (issue #101) is selected by the tree's configured
    # file types: a change touching a configured extension runs it.
    # The .gd overlap is script-cap's, not file-cap's: when a
    # script-cap command is registered in this registry (the Godot
    # toolset is installed), .gd changes are already script-cap's
    # selection above — and when .gd changes are in the set at all,
    # that selection has run (or degraded) on them — so file-cap
    # never double-runs .gd inside the umbrella. A standalone
    # `prove file-cap` still covers .gd under the default types.
    # A malformed file_types declaration falls back to the default
    # extensions for *selection* only: selecting file-cap then
    # surfaces the declaration problem as its FAIL.
    configured, ft_problem = file_types(root)
    if ft_problem:
        configured = default_file_types()
    cap_exts = {ext for entry in configured for ext in entry.extensions}
    script_cap_registered = any(
        c.group == "prove" and c.name == "script-cap" for c in registry.commands()
    )
    if script_cap_registered or has_gd:
        cap_exts.discard(".gd")
    has_cap = any(
        Path(path).suffix.lower() in cap_exts for path in changed
    )
    # A tools-shaped tree carries the registry surfaces the contracts /
    # catalogs checks apply to. The sniff used to test only for a
    # generated/ folder or the old src/wdbtools layout; since step 4
    # the toolsets live in packages/gameright-* beside the root
    # distribution, so a packages/ row of them is the same signal.
    # (The src/wdbtools clause went with issue #98: the root
    # distribution is a pure metapackage now and lives nowhere.)
    packages_dir = root / "packages"
    tools_shaped = (
        (root / "generated").is_dir()
        or (packages_dir.is_dir() and any(packages_dir.glob("gameright-*")))
    )

    tools_trigger = tools_shaped and (
        has_py or any(p.startswith("generated/") for p in changed)
    )

    # The tree's ruleset, where it declares one (issue #277): an
    # entry disables its check outright, or replaces the built-in
    # trigger above with `when` path patterns matched against the
    # changed paths (fnmatch, * spans folders — the demo's rule).
    # An entry's `always` stated form (issue #747) stands the
    # check in the tree's always-run set: it runs on every change
    # set, the trigger — built-in or `when` — no longer deciding.
    # gd-load keeps its --gates switch on top of either trigger:
    # the flag is the operator's say-so for a runtime gate, not a
    # path condition, so a ruleset cannot switch it on by itself
    # — nor can `always`, which is a selection stated form, not
    # the operator's say-so.
    def _selected(name: str, builtin: bool) -> bool:
        if rules is None:
            return builtin
        entry = rules[name]
        if not entry["enabled"]:
            return False
        if entry["always"]:
            return True
        if entry["when"] is not None:
            return any(
                fnmatch.fnmatchcase(path, pattern)
                for path in changed
                for pattern in entry["when"]
            )
        return builtin

    plan: list[tuple[str, Found]] = []

    def run(name: str, found: Found) -> None:
        plan.append((name, found))

    if _selected("script-cap", has_gd):
        script_cap = _godot_tool("gameright.godot.prove", "script_cap")
        if script_cap is None:
            run("script-cap", _godot_missing("script-cap"))
        else:
            _sc_kw: dict[str, str] = {}
            if _base_for("script-cap") is not None:
                _sc_kw["baseline_base"] = _base_for("script-cap")
            if _change_for("script-cap") is not None:
                _sc_kw["change_base"] = _change_for("script-cap")
            run("script-cap", script_cap(root, **_sc_kw))
    if _selected("gd-load", has_gd) and gates:
        gd_load = _godot_tool("gameright.godot.gates", "gd_load")
        if gd_load is None:
            run("gd-load", _godot_missing("gd-load"))
        else:
            run(
                "gd-load",
                gd_load(root, base=range_spec, timeout=timeout),
            )
    if _selected("file-cap", has_cap):
        _fc_kw: dict[str, str] = {}
        if _base_for("file-cap") is not None:
            _fc_kw["baseline_base"] = _base_for("file-cap")
        if _change_for("file-cap") is not None:
            _fc_kw["change_base"] = _change_for("file-cap")
        run("file-cap", file_cap(root, **_fc_kw))
    # floor-check (issue #843) judges the tree's declared
    # language-version floors: selected by the code it judges
    # (a .py change), by a floor declaration's own change (a
    # pyproject or project.godot), and by the CI surface it
    # judges (a workflow file).
    has_floor_surface = any(
        Path(path).name in ("pyproject.toml", "project.godot")
        or path.startswith(".github/workflows/")
        for path in changed
    )
    if _selected("floor-check", has_py or has_floor_surface):
        run("floor-check", floor_check(root))
    # word-ban (issue #1900) censuses the tree's standing hand
    # text rather than the change set: any change at all can
    # carry a banned word in, so any non-empty change set
    # selects it.
    if _selected("word-ban", bool(changed)):
        run("word-ban", word_ban(root, None))
    if _selected("load-graph", has_docs):
        run("load-graph", load_graph(root))
    if _selected("docs-size", has_docs):
        if rules is None:
            _ds_kw: dict[str, str] = {}
            if _base_for("docs-size") is not None:
                _ds_kw["baseline_base"] = _base_for("docs-size")
            if _change_for("docs-size") is not None:
                _ds_kw["change_base"] = _change_for("docs-size")
            run("docs-size", docs_size(root, **_ds_kw))
        else:
            entry = rules["docs-size"]
            _ds_kw = {}
            if _base_for("docs-size") is not None:
                _ds_kw["baseline_base"] = _base_for("docs-size")
            if _change_for("docs-size") is not None:
                _ds_kw["change_base"] = _change_for("docs-size")
            run(
                "docs-size",
                docs_size(
                    root,
                    limit=entry["limit"],
                    tiers=entry["tiers"],
                    components=entry["components"],
                    **_ds_kw,
                ),
            )
    if _selected("contracts", tools_trigger):
        run("contracts", contracts_check(registry))
    if _selected("catalogs", tools_trigger):
        run("catalogs", catalogs_check(root, registry))
    # The diff-semantic checks (issue #546): the detectors judge
    # the change set itself, so their triggers are the change
    # set's own shape — drift any change at all (a removal can
    # ride any of them), claim a code change (the prose it reads
    # lives in code files), stale a .py change (the docstrings
    # and help text it reads are Python's). Each reads the same
    # range the selection was made over.
    if _selected("diff-drift", bool(changed)):
        run(
            "diff-drift",
            diff_drift(
                root,
                range_spec=range_spec,
                allow=rules["diff-drift"]["allow"] if rules is not None else (),
            ),
        )
    if _selected("diff-claim", has_py or has_gd):
        run("diff-claim", diff_claim(root, range_spec=range_spec))
    if _selected("diff-stale", has_py):
        run("diff-stale", diff_stale(root, range_spec=range_spec))
    if _selected("selftests", has_py):
        run("selftests", selftests_run(root, timeout=timeout))

    scope = f"range {range_spec}" if range_spec else "working tree"

    # The case universe (issue #545, slices S2/S4): declared
    # cases plus derived ones, selected by their own routes
    # over the same change set, run after the built-in
    # checks, every verdict recorded in the ledger. The
    # reached set (issue #747) selects beside the routes:
    # the cases the tree's code map reaches from the same
    # change set, derived here where the map stands and
    # handed to the planner as ids.
    case_outcomes: list[CaseOutcome] = []
    case_problem = ""
    derived_count = len(universe) - len(declared) if universe is not None else 0
    reached_ids: set[str] = set()
    reached_area_names: list[str] = []
    reached_selected: list[str] = []
    if universe is not None:
        coverage, _map_present = code_map_coverage(root)
        if coverage is not None:
            reached_list, reached_area_names = reached_cases(
                universe, coverage, changed
            )
            reached_ids = {case.id for case in reached_list}
        to_run, to_record = plan_cases(
            universe,
            changed,
            changed_statuses(root, range_spec),
            reached=reached_ids,
        )
        selected_ids = {case.id for case in to_run} | {
            case.id for case in to_record
        }
        reached_selected = [
            case.id
            for case in universe
            if case.id in reached_ids & selected_ids
        ]
        if to_run or to_record:
            # The base checkout stands only while cases
            # run: the red-on-main probe is the discipline's
            # last step over a standing failure, and a run
            # with nothing to probe never pays for it.
            with _base_tree(root, range_spec) as main_root:
                case_outcomes, case_problem = execute_cases(
                    root,
                    to_run,
                    to_record,
                    registry=registry,
                    rules=rules,
                    timeout=timeout,
                    range_spec=range_spec,
                    main_root=main_root if to_run else None,
                )
    if case_problem and not case_outcomes:
        return Found(
            lines=[
                "prove: the tree's declared cases could not be "
                "run; no case verdicts were recorded.",
                f"FAIL\t{case_problem}",
            ],
            status="FAIL",
            fields={
                "changed": len(changed),
                "checks": len(plan),
                "error": "case-run-unrecorded",
            },
        )
    if not plan and not case_outcomes:
        if rules is not None:
            empty = Found(
                lines=[
                    f"prove: {len(changed)} changed path(s) in the {scope}; "
                    "no checks selected for them.",
                    f"The tree's ruleset ({PROVE_RULES_FILE}) drove the "
                    "selection: no enabled check's trigger matched the "
                    "changed paths.",
                ],
                fields={
                    "changed": len(changed),
                    "checks": 0,
                    "ruleset": PROVE_RULES_FILE,
                },
            )
        else:
            empty = Found(
                lines=[
                    f"prove: {len(changed)} changed path(s) in the {scope}; "
                    "no checks selected for them.",
                    "Checks are selected by what changed: .gd -> script-cap "
                    "(+ gd-load with --gates), a configured file type's "
                    "extensions -> file-cap, design/docs -> load-graph + "
                    "docs-size, .py -> selftests (+ contracts/catalogs in a "
                    "tools-shaped tree); the diff-semantic checks judge "
                    "any change (diff-drift), a code change (diff-claim) "
                    "or a .py change (diff-stale).",
                ],
                fields={"changed": len(changed), "checks": 0},
            )
        if universe is not None:
            if derived_count:
                empty.lines.append(
                    f"cases: {len(universe)} in the universe "
                    f"({len(declared)} declared in "
                    "design/prove_cases.yaml, "
                    f"{derived_count} derived), none selected "
                    "for this change set."
                )
            else:
                empty.lines.append(
                    f"cases: {len(declared)} declared in "
                    "design/prove_cases.yaml, none selected for this "
                    "change set."
                )
            empty.fields["cases"] = len(universe)
        return empty

    # A surface declared not to enforce sizes is not shown the
    # size checks (issue #1942): they ran and recorded, and only
    # an instrument that could not judge still speaks. Every
    # other check stands whole.
    if surface_quiet(root):
        plan = [
            (name, found) for name, found in plan
            if name not in SIZE_CHECKS or "error" in found.fields
        ]
    lines = [
        f"prove: {len(changed)} changed path(s) in the {scope}, "
        f"{len(plan)} check(s) selected"
    ]
    if rules is not None:
        lines.append(
            f"ruleset: {PROVE_RULES_FILE} — the selection and failure "
            "classes are the tree's own; a failing check's line "
            "carries its classes"
        )
        always_names = [
            name for name, _found in plan if rules[name]["always"]
        ]
        if always_names:
            lines.append(
                f"always-run: {', '.join(always_names)} — the tree's "
                "ruleset states these checks to run on every "
                "change set"
            )
    # The verdict lines carry their owning address (issue
    # #1008's door, at its job since issue #1227): the
    # tree's row→door join (design/routes.yaml's `systems:`
    # lists, read once here via doorjoin) over each check's
    # implementing system and each case's covers, the whole
    # door.job where the joined door carries the job the
    # work answers to, so a report routes a verdict from the
    # verdict's own fields. A system or area the join does
    # not govern stamps nothing — the owner is the tree's
    # stated form, never a guess made here.
    join = routes_join(root)
    jobs = routes_jobs_by_door(root)
    addresses_by_check = check_addresses(join, jobs)
    addresses_by_case = {
        outcome.case.id: case_addresses(outcome.case, join, jobs)
        for outcome in case_outcomes
    }
    failed = 0
    saw_pass = False
    failed_classes: set[str] = set()
    gate_off_failed: list[str] = []
    for name, found in plan:
        parts: list[str] = []
        # A gate stood down by the tree's configuration
        # (issue #1751): the check ran and its failure is
        # measured, not blocking — carried apart from the
        # failure tally and the failure classes, and named
        # on the verdict line, so the run's green over it
        # reads as the configuration's act, not the check's
        # pass.
        gate_off = (
            rules is not None
            and found.status == "FAIL"
            and (
                rules[name]["gate"] == "off"
                if name not in SIZE_CHECKS
                else gate_off_for(root, name)
            )
        )
        if rules is not None and found.status == "FAIL" and rules[name]["classes"]:
            parts += rules[name]["classes"]
            if not gate_off:
                failed_classes.update(rules[name]["classes"])
        if gate_off:
            parts.append("gate off by configuration — measured, not blocking")
        parts += [
            f"door: {address}"
            for address in addresses_by_check.get(name, ())
        ]
        label = f"check {name}: {found.status}"
        if parts:
            label += f" ({', '.join(parts)})"
        lines.append(label)
        if found.status == "FAIL":
            if gate_off:
                gate_off_failed.append(name)
            else:
                failed += 1
            lines += ["  " + line for line in found.lines]
        elif found.fields.get("gameright_godot") == "missing":
            # A Godot-side check skipped for want of the toolset says
            # why, in plain words — a bare INFO would read as a pass.
            lines += ["  " + line for line in found.lines]
        elif found.status == "PASS":
            saw_pass = True
    if gate_off_failed:
        lines.append(
            f"gate off by configuration: {', '.join(gate_off_failed)} "
            f"— the tree's prove ruleset ({PROVE_RULES_FILE}) stands "
            "these checks' gates down; their failures above are "
            "measured, not blocking"
        )
    case_failed = 0
    case_skipped = 0
    case_carried = 0
    case_flaky = 0
    case_failed_classes: set[str] = set()
    if universe is not None:
        ran = [o for o in case_outcomes if o.verdict != "SKIPPED"]
        case_skipped = len(case_outcomes) - len(ran)
        if derived_count:
            lines.append(
                f"cases: {len(ran)} run, {case_skipped} recorded "
                f"skipped, of {len(universe)} in the universe "
                f"({len(declared)} declared, {derived_count} derived)"
            )
        else:
            lines.append(
                f"cases: {len(ran)} run, {case_skipped} recorded "
                f"skipped, of {len(declared)} declared"
            )
        if reached_selected:
            lines.append(
                "code map: "
                f"{', '.join(reached_selected)} reached through "
                f"their areas ({', '.join(reached_area_names)}) — "
                "the change set carries paths inside them"
            )
        for outcome in case_outcomes:
            lines += outcome_lines(
                outcome,
                addresses=addresses_by_case.get(outcome.case.id, ()),
            )
            if outcome.mark == "flaky":
                case_flaky += 1
            if outcome.verdict in ("FAIL", "UNRUNNABLE"):
                if outcome.mark == "red-on-main":
                    # Carried, not taxed (issue #747): the
                    # failure stands at the base too, so it
                    # counts apart — never in the run's
                    # failure tally, never in its classes.
                    case_carried += 1
                else:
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
    status = "FAIL" if (failed or case_failed) else ("PASS" if saw_pass else "INFO")
    fields = {"changed": len(changed), "checks": len(plan), "failed": failed}
    if gate_off_failed:
        fields["gate_off"] = ",".join(gate_off_failed)
    if universe is not None:
        fields["cases"] = len(universe)
        fields["cases_run"] = len(case_outcomes) - case_skipped
        fields["cases_failed"] = case_failed
        fields["cases_skipped"] = case_skipped
        if case_carried:
            fields["cases_carried"] = case_carried
        if case_flaky:
            fields["cases_flaky"] = case_flaky
        if derived_count:
            fields["cases_derived"] = derived_count
    if rules is not None:
        fields["ruleset"] = PROVE_RULES_FILE
    if rules is not None or case_failed_classes:
        fields["failed_classes"] = sorted(failed_classes | case_failed_classes)
    return Found(
        lines=lines,
        status=status,
        fields=fields,
    )
