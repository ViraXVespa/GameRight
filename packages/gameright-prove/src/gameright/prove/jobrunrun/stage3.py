from __future__ import annotations
from ..jobrun import (
    CaseOutcome,
    Found,
    PROVE_CHECK_NAMES,
    PROVE_RULES_FILE,
    Path,
    ROUTES_FILE,
    Registry,
    _godot_missing,
    _godot_tool,
    _missing_root,
    _negative_timeout,
    _refusal,
    case_addresses,
    case_universe,
    catalogs_check,
    check_addresses,
    contracts_check,
    diff_claim,
    diff_drift,
    diff_stale,
    docs_size,
    execute_cases,
    file_cap,
    floor_check,
    load_graph,
    load_registry,
    outcome_lines,
    prove_ruleset,
    read_routes,
    routes_jobs,
    routes_jobs_by_door,
    routes_join,
    selftests_run,
    word_ban,
)


class _ProveJobRunStage3:
    def _stage3(self) -> bool:
        if self.rules is not None:
            self.lines.append(
                f"ruleset: {PROVE_RULES_FILE} — the failure classes "
                "and the size checks' bases are the tree's own; a "
                "failing check's line carries its classes"
            )
        self.failed = 0
        self.saw_pass = False
        self.failed_classes: set[str] = set()
        for self.name, self.found in self.plan:
            self.parts: list[str] = []
            if self.rules is not None and self.found.status == "FAIL" and self.rules[self.name]["classes"]:
                self.parts += self.rules[self.name]["classes"]
                self.failed_classes.update(self.rules[self.name]["classes"])
            self.parts += [
                f"door: {stamp}" for stamp in self.addresses_by_check.get(self.name, ())
            ]
            self.label = f"check {self.name}: {self.found.status}"
            if self.parts:
                self.label += f" ({', '.join(self.parts)})"
            self.lines.append(self.label)
            if self.found.status == "FAIL":
                self.failed += 1
                self.lines += ["  " + line for line in self.found.lines]
            elif self.found.fields.get("gameright_godot") == "missing":
                self.lines += ["  " + line for line in self.found.lines]
            elif self.found.status == "PASS":
                self.saw_pass = True
        self.lines += self.gate_note
        self.case_failed = 0
        self.case_skipped = 0
        self.case_flaky = 0
        self.case_failed_classes: set[str] = set()
        if self.addressed:
            self.ran = [o for o in self.case_outcomes if o.verdict != "SKIPPED"]
            self.case_skipped = len(self.case_outcomes) - len(self.ran)
            self.lines.append(
                f"cases: {len(self.ran)} run, {self.case_skipped} recorded "
                f"skipped, of {len(self.addressed)} standing at {self.address}"
            )
            for self.outcome in self.case_outcomes:
                self.lines += outcome_lines(
                    self.outcome,
                    addresses=self.addresses_by_case.get(self.outcome.case.id, ()),
                )
                if self.outcome.mark == "flaky":
                    self.case_flaky += 1
                if self.outcome.verdict in ("FAIL", "UNRUNNABLE"):
                    # Nothing is carried here: no change set's
                    # base stands under an address run, so no
                    # outcome arrives marked red-on-main.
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
        self.status = (
            "FAIL" if (self.failed or self.case_failed) else ("PASS" if self.saw_pass else "INFO")
        )
        self.fields: dict[str, object] = {
            "address": self.address,
            "checks": len(self.plan),
            "failed": self.failed,
        }
        if self.addressed:
            self.fields["cases"] = len(self.addressed)
            self.fields["cases_run"] = len(self.case_outcomes) - self.case_skipped
            self.fields["cases_failed"] = self.case_failed
            self.fields["cases_skipped"] = self.case_skipped
            if self.case_flaky:
                self.fields["cases_flaky"] = self.case_flaky
        if self.rules is not None:
            self.fields["ruleset"] = PROVE_RULES_FILE
        if self.rules is not None or self.case_failed_classes:
            self.fields["failed_classes"] = sorted(self.failed_classes | self.case_failed_classes)
        self.result = Found(lines=self.lines, status=self.status, fields=self.fields)
        return False
