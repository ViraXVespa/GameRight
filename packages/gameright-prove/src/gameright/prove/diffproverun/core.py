from __future__ import annotations
from ..diffprove import (
    CaseOutcome,
    Found,
    PROVE_RULES_FILE,
    Path,
    Registry,
    SIZE_CHECKS,
    _base_tree,
    _changed_paths,
    _git,
    _godot_missing,
    _godot_tool,
    _missing_root,
    _negative_timeout,
    case_addresses,
    case_universe,
    catalogs_check,
    changed_statuses,
    check_addresses,
    code_map_coverage,
    contracts_check,
    default_file_types,
    diff_claim,
    diff_drift,
    diff_stale,
    docs_size,
    execute_cases,
    file_cap,
    file_types,
    floor_check,
    fnmatch,
    gate_off_for,
    load_graph,
    load_registry,
    outcome_lines,
    plan_cases,
    prove_ruleset,
    reached_cases,
    routes_jobs_by_door,
    routes_join,
    run_one_case,
    selftests_run,
    surface_quiet,
    word_ban,
)
from .stage1 import _ProveDiffRunStage1
from .stage2 import _ProveDiffRunStage2
from .stage3 import _ProveDiffRunStage3
from .stage4 import _ProveDiffRunStage4
from .stage5 import _ProveDiffRunStage5
from .stage6 import _ProveDiffRunStage6


class _ProveDiffRun(_ProveDiffRunStage1, _ProveDiffRunStage2, _ProveDiffRunStage3, _ProveDiffRunStage4, _ProveDiffRunStage5, _ProveDiffRunStage6):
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
    claims — the judgement a pull request's own checks run.
    In that form the movement is measurement, never the
    head's failure (issue #2841): the baselines bank in the
    weekly consolidation act, and the checks fail a change
    only on the claims' form, the problems in the records
    the change itself carries.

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
    def __init__(self, 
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
    ):
        self.root = root
        self.range_spec = range_spec
        self.timeout = timeout
        self.registry = registry
        self.gates = gates
        self.case_id = case_id
        self.job = job
        self.baseline_base = baseline_base
        self.change_base = change_base
        self.scope_paths = scope_paths
        self.result = None


    def _base_for(self, name: str) -> str | None:
        if self.baseline_base is not None:
            return self.baseline_base
        if self.rules is not None:
            return self.rules[name]["baseline_base"]
        return None

    def _change_for(self, name: str) -> str | None:
        if self.change_base is not None:
            return self.change_base
        if self.rules is not None:
            return self.rules[name]["change_base"]
        return None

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
    def _selected(self, name: str, builtin: bool) -> bool:
        if self.rules is None:
            return builtin
        entry = self.rules[name]
        if not entry["enabled"]:
            return False
        if entry["always"]:
            return True
        if entry["when"] is not None:
            return any(
                fnmatch.fnmatchcase(path, pattern)
                for path in self.changed
                for pattern in entry["when"]
            )
        return builtin

    def run(self, name: str, found: Found) -> None:
        self.plan.append((name, found))

    def execute(self):
        for stage in (self._stage1, self._stage2, self._stage3, self._stage4, self._stage5, self._stage6):
            if stage():
                return self.result
        return self.result
