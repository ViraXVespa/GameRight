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


class _ProveDiffRunStage6:
    def _stage6(self) -> bool:
        if self.universe is not None:
            self.ran = [o for o in self.case_outcomes if o.verdict != "SKIPPED"]
            self.case_skipped = len(self.case_outcomes) - len(self.ran)
            if self.derived_count:
                self.lines.append(
                    f"cases: {len(self.ran)} run, {self.case_skipped} recorded "
                    f"skipped, of {len(self.universe)} in the universe "
                    f"({len(self.declared)} declared, {self.derived_count} derived)"
                )
            else:
                self.lines.append(
                    f"cases: {len(self.ran)} run, {self.case_skipped} recorded "
                    f"skipped, of {len(self.declared)} declared"
                )
            if self.reached_selected:
                self.lines.append(
                    "code map: "
                    f"{', '.join(self.reached_selected)} reached through "
                    f"their areas ({', '.join(self.reached_area_names)}) — "
                    "the change set carries paths inside them"
                )
            for self.outcome in self.case_outcomes:
                self.lines += outcome_lines(
                    self.outcome,
                    addresses=self.addresses_by_case.get(self.outcome.case.id, ()),
                )
                if self.outcome.mark == "flaky":
                    self.case_flaky += 1
                if self.outcome.verdict in ("FAIL", "UNRUNNABLE"):
                    if self.outcome.mark == "red-on-main":
                        # Carried, not taxed (issue #747): the
                        # failure stands at the base too, so it
                        # counts apart — never in the run's
                        # failure tally, never in its classes.
                        self.case_carried += 1
                    else:
                        self.case_failed += 1
                        if self.outcome.verdict == "FAIL":
                            self.case_failed_classes.update(self.outcome.case.classes)
                elif self.outcome.verdict == "PASS":
                    self.saw_pass = True
            if self.case_problem:
                self.lines.append(
                    "cases: the verdicts above could not be recorded "
                    f"in the ledger: {self.case_problem}"
                )
                self.case_failed += 1
        self.status = "FAIL" if (self.failed or self.case_failed) else ("PASS" if self.saw_pass else "INFO")
        self.fields = {"changed": len(self.changed), "checks": len(self.plan), "failed": self.failed}
        if self.gate_off_failed:
            self.fields["gate_off"] = ",".join(self.gate_off_failed)
        if self.universe is not None:
            self.fields["cases"] = len(self.universe)
            self.fields["cases_run"] = len(self.case_outcomes) - self.case_skipped
            self.fields["cases_failed"] = self.case_failed
            self.fields["cases_skipped"] = self.case_skipped
            if self.case_carried:
                self.fields["cases_carried"] = self.case_carried
            if self.case_flaky:
                self.fields["cases_flaky"] = self.case_flaky
            if self.derived_count:
                self.fields["cases_derived"] = self.derived_count
        if self.rules is not None:
            self.fields["ruleset"] = PROVE_RULES_FILE
        if self.rules is not None or self.case_failed_classes:
            self.fields["failed_classes"] = sorted(self.failed_classes | self.case_failed_classes)
        self.result = Found(
            lines=self.lines,
            status=self.status,
            fields=self.fields,
        )
        return False
