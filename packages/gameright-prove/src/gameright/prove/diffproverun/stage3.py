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
    _load_diff,
    _missing_root,
    _negative_timeout,
    case_addresses,
    case_universe,
    catalogs_check,
    changed_statuses,
    check_addresses,
    code_map_coverage,
    conditional_deps_check,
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


class _ProveDiffRunStage3:
    def _stage3(self) -> bool:
        # floor-check (issue #843) judges the tree's declared
        # language-version floors: selected by the code it judges
        # (a .py change), by a floor declaration's own change (a
        # pyproject or project.godot), and by the CI surface it
        # judges (a workflow file).
        self.has_floor_surface = any(
            Path(path).name in ("pyproject.toml", "project.godot")
            or path.startswith(".github/workflows/")
            for path in self.changed
        )
        if self._selected("floor-check", self.has_py or self.has_floor_surface):
            self.run("floor-check", floor_check(self.root))
        # word-ban (issue #1900) censuses the tree's standing hand
        # text rather than the change set: any change at all can
        # carry a banned word in, so any non-empty change set
        # selects it.
        if self._selected("word-ban", bool(self.changed)):
            self.run("word-ban", word_ban(self.root, None))
        if self._selected("load-graph", self.has_docs):
            self.run("load-graph", load_graph(self.root))
        if self._selected("docs-size", self.has_docs):
            if self.rules is None:
                self._ds_kw: dict[str, str] = {}
                if self._base_for("docs-size") is not None:
                    self._ds_kw["baseline_base"] = self._base_for("docs-size")
                if self._change_for("docs-size") is not None:
                    self._ds_kw["change_base"] = self._change_for("docs-size")
                self.run("docs-size", docs_size(self.root, **self._ds_kw))
            else:
                self.entry = self.rules["docs-size"]
                self._ds_kw = {}
                if self._base_for("docs-size") is not None:
                    self._ds_kw["baseline_base"] = self._base_for("docs-size")
                if self._change_for("docs-size") is not None:
                    self._ds_kw["change_base"] = self._change_for("docs-size")
                self.run(
                    "docs-size",
                    docs_size(
                        self.root,
                        limit=self.entry["limit"],
                        tiers=self.entry["tiers"],
                        components=self.entry["components"],
                        **self._ds_kw,
                    ),
                )
        if self._selected("contracts", self.tools_trigger):
            self.run("contracts", contracts_check(self.registry))
        if self._selected("catalogs", self.tools_trigger):
            self.run("catalogs", catalogs_check(self.root, self.registry))
        # conditional-deps (issue #2121) judges the tree's
        # declarations against its code: a .py change can
        # carry a conditional import in, and a pyproject
        # change is a declaration's own move — either
        # selects it.
        self.has_pyproject = any(
            Path(path).name == "pyproject.toml" for path in self.changed
        )
        if self._selected(
            "conditional-deps", self.has_py or self.has_pyproject
        ):
            self.run(
                "conditional-deps", conditional_deps_check(self.root)
            )
        # The diff-semantic checks (issue #546): the detectors judge
        # the change set itself, so their triggers are the change
        # set's own shape — drift any change at all (a removal can
        # ride any of them), claim a code change (the prose it reads
        # lives in code files), stale a .py change (the docstrings
        # and help text it reads are Python's). Each reads the same
        # range the selection was made over. The reading is taken
        # once for the act and threaded to the detectors that stand
        # selected (GR #2668): a _Diff is a pure reading of the
        # root and the range, its consumers mutate nothing on it,
        # and nothing writes to the tree between the detectors —
        # a reading per detector re-read the identical change set
        # at the spawn price. Where the one load refuses (a Found),
        # the detectors load their own as they always have, so
        # each refusal keeps its own check's words.
        drift_selected = self._selected("diff-drift", bool(self.changed))
        claim_selected = self._selected(
            "diff-claim", self.has_py or self.has_gd
        )
        stale_selected = self._selected("diff-stale", self.has_py)
        shared = None
        if drift_selected or claim_selected or stale_selected:
            loaded = _load_diff(self.root, self.range_spec, "diff")
            if not isinstance(loaded, Found):
                shared = loaded
        if drift_selected:
            self.run(
                "diff-drift",
                diff_drift(
                    self.root,
                    range_spec=self.range_spec,
                    allow=self.rules["diff-drift"]["allow"] if self.rules is not None else (),
                    diff=shared,
                ),
            )
        if claim_selected:
            self.run("diff-claim", diff_claim(self.root, range_spec=self.range_spec, diff=shared))
        if stale_selected:
            self.run("diff-stale", diff_stale(self.root, range_spec=self.range_spec, diff=shared))
        if self._selected("selftests", self.has_py):
            self.run("selftests", selftests_run(self.root, timeout=self.timeout))

        self.scope = f"range {self.range_spec}" if self.range_spec else "working tree"

        # The case universe (issue #545, slices S2/S4): declared
        # cases plus derived ones, selected by their own routes
        # over the same change set, run after the built-in
        # checks, every verdict recorded in the ledger. The
        # reached set (issue #747) selects beside the routes:
        # the cases the tree's code map reaches from the same
        # change set, derived here where the map stands and
        # handed to the planner as ids.
        self.case_outcomes: list[CaseOutcome] = []
        self.case_problem = ""
        self.derived_count = len(self.universe) - len(self.declared) if self.universe is not None else 0
        self.reached_ids: set[str] = set()
        self.reached_area_names: list[str] = []
        self.reached_selected: list[str] = []
        return False
