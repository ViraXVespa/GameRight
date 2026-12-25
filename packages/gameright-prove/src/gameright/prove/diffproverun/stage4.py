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


class _ProveDiffRunStage4:
    def _stage4(self) -> bool:
        if self.universe is not None:
            self.coverage, self._map_present = code_map_coverage(self.root)
            if self.coverage is not None:
                self.reached_list, self.reached_area_names = reached_cases(
                    self.universe, self.coverage, self.changed
                )
                self.reached_ids = {case.id for case in self.reached_list}
            self.to_run, self.to_record = plan_cases(
                self.universe,
                self.changed,
                changed_statuses(self.root, self.range_spec),
                reached=self.reached_ids,
            )
            self.selected_ids = {case.id for case in self.to_run} | {
                case.id for case in self.to_record
            }
            self.reached_selected = [
                case.id
                for case in self.universe
                if case.id in self.reached_ids & self.selected_ids
            ]
            if self.to_run or self.to_record:
                # The base checkout stands only while cases
                # run: the red-on-main probe is the discipline's
                # last step over a standing failure, and a run
                # with nothing to probe never pays for it.
                with _base_tree(self.root, self.range_spec) as self.main_root:
                    self.case_outcomes, self.case_problem = execute_cases(
                        self.root,
                        self.to_run,
                        self.to_record,
                        registry=self.registry,
                        rules=self.rules,
                        timeout=self.timeout,
                        range_spec=self.range_spec,
                        main_root=self.main_root if self.to_run else None,
                    )
        if self.case_problem and not self.case_outcomes:
            self.result = Found(
                lines=[
                    "prove: the tree's declared cases could not be "
                    "run; no case verdicts were recorded.",
                    f"FAIL\t{self.case_problem}",
                ],
                status="FAIL",
                fields={
                    "changed": len(self.changed),
                    "checks": len(self.plan),
                    "error": "case-run-unrecorded",
                },
            )
            return True
        if not self.plan and not self.case_outcomes:
            if self.rules is not None:
                self.empty = Found(
                    lines=[
                        f"prove: {len(self.changed)} changed path(s) in the {self.scope}; "
                        "no checks selected for them.",
                        f"The tree's ruleset ({PROVE_RULES_FILE}) drove the "
                        "selection: no enabled check's trigger matched the "
                        "changed paths.",
                    ],
                    fields={
                        "changed": len(self.changed),
                        "checks": 0,
                        "ruleset": PROVE_RULES_FILE,
                    },
                )
            else:
                self.empty = Found(
                    lines=[
                        f"prove: {len(self.changed)} changed path(s) in the {self.scope}; "
                        "no checks selected for them.",
                        "Checks are selected by what changed: .gd -> script-cap "
                        "(+ gd-load with --gates), a configured file type's "
                        "extensions -> file-cap, design/docs -> load-graph + "
                        "docs-size, .py -> selftests (+ contracts/catalogs in a "
                        "tools-shaped tree); the diff-semantic checks judge "
                        "any change (diff-drift), a code change (diff-claim) "
                        "or a .py change (diff-stale).",
                    ],
                    fields={"changed": len(self.changed), "checks": 0},
                )
            if self.universe is not None:
                if self.derived_count:
                    self.empty.lines.append(
                        f"cases: {len(self.universe)} in the universe "
                        f"({len(self.declared)} declared in "
                        "design/prove_cases.yaml, "
                        f"{self.derived_count} derived), none selected "
                        "for this change set."
                    )
                else:
                    self.empty.lines.append(
                        f"cases: {len(self.declared)} declared in "
                        "design/prove_cases.yaml, none selected for this "
                        "change set."
                    )
                self.empty.fields["cases"] = len(self.universe)
            self.result = self.empty
            return True

        # A surface declared not to enforce sizes is not shown the
        # size checks (issue #1942): they ran and recorded, and only
        # an instrument that could not judge still speaks. Every
        # other check stands whole.
        if surface_quiet(self.root):
            self.plan = [
                (name, found) for name, found in self.plan
                if name not in SIZE_CHECKS or "error" in found.fields
            ]
        self.lines = [
            f"prove: {len(self.changed)} changed path(s) in the {self.scope}, "
            f"{len(self.plan)} check(s) selected"
        ]
        return False
