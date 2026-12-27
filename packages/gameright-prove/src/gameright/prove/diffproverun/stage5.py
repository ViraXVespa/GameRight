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


class _ProveDiffRunStage5:
    def _stage5(self) -> bool:
        if self.rules is not None:
            self.lines.append(
                f"ruleset: {PROVE_RULES_FILE} — the selection and failure "
                "classes are the tree's own; a failing check's line "
                "carries its classes"
            )
            self.always_names = [
                name for name, _found in self.plan if self.rules[name]["always"]
            ]
            if self.always_names:
                self.lines.append(
                    f"always-run: {', '.join(self.always_names)} — the tree's "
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
        self.join = routes_join(self.root)
        self.jobs = routes_jobs_by_door(self.root)
        self.addresses_by_check = check_addresses(self.join, self.jobs)
        self.addresses_by_case = {
            outcome.case.id: case_addresses(outcome.case, self.join, self.jobs)
            for outcome in self.case_outcomes
        }
        self.failed = 0
        self.saw_pass = False
        self.failed_classes: set[str] = set()
        self.gate_off_failed: list[str] = []
        for self.name, self.found in self.plan:
            self.parts: list[str] = []
            # A gate stood down by the tree's configuration
            # (issue #1751): the check ran and its failure is
            # measured, not blocking — carried apart from the
            # failure tally and the failure classes, and named
            # on the verdict line, so the run's green over it
            # reads as the configuration's act, not the check's
            # pass.
            self.gate_off = (
                self.rules is not None
                and self.found.status == "FAIL"
                and (
                    self.rules[self.name]["gate"] == "off"
                    if self.name not in SIZE_CHECKS
                    else gate_off_for(self.root, self.name)
                )
            )
            if self.rules is not None and self.found.status == "FAIL" and self.rules[self.name]["classes"]:
                self.parts += self.rules[self.name]["classes"]
                if not self.gate_off:
                    self.failed_classes.update(self.rules[self.name]["classes"])
            if self.gate_off:
                self.parts.append("gate off by configuration — measured, not blocking")
            if self.found.fields.get("findings"):
                # A check that counts its findings states the
                # count on its verdict line (issue #2126): the
                # verdict line is what every render of the
                # umbrella preserves, so the total stands on
                # the face a reader cures from — the body whole,
                # or the line names the whole a served slice
                # is part of.
                self.parts.append(
                    f"{self.found.fields['findings']} finding(s)"
                )
            self.parts += [
                f"door: {address}"
                for address in self.addresses_by_check.get(self.name, ())
            ]
            self.label = f"check {self.name}: {self.found.status}"
            if self.parts:
                self.label += f" ({', '.join(self.parts)})"
            self.lines.append(self.label)
            if self.found.status == "FAIL":
                if self.gate_off:
                    self.gate_off_failed.append(self.name)
                else:
                    self.failed += 1
                self.lines += ["  " + line for line in self.found.lines]
            elif self.found.fields.get("gameright_godot") == "missing":
                # A Godot-side check skipped for want of the toolset says
                # why, in plain words — a bare INFO would read as a pass.
                self.lines += ["  " + line for line in self.found.lines]
            elif self.found.status == "PASS":
                self.saw_pass = True
        if self.gate_off_failed:
            self.lines.append(
                f"gate off by configuration: {', '.join(self.gate_off_failed)} "
                f"— the tree's prove ruleset ({PROVE_RULES_FILE}) stands "
                "these checks' gates down; their failures above are "
                "measured, not blocking"
            )
        self.case_failed = 0
        self.case_skipped = 0
        self.case_carried = 0
        self.case_flaky = 0
        self.case_failed_classes: set[str] = set()
        return False
