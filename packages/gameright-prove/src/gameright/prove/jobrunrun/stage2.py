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
    conditional_deps_check,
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


class _ProveJobRunStage2:
    def _stage2(self) -> bool:
        for self.name in self.selected:
            if self.name == "script-cap":
                self.script_cap = _godot_tool("gameright.godot.prove", "script_cap")
                if self.script_cap is None:
                    self.plan.append((self.name, _godot_missing("script-cap")))
                else:
                    self.kw: dict[str, str] = {}
                    if self._base_for(self.name) is not None:
                        self.kw["baseline_base"] = self._base_for(self.name)
                    if self._change_for(self.name) is not None:
                        self.kw["change_base"] = self._change_for(self.name)
                    self.plan.append((self.name, self.script_cap(self.root, **self.kw)))
            elif self.name == "gd-load":
                if not self.gates:
                    self.unrun_gates.append(self.name)
                    continue
                self.gd_load = _godot_tool("gameright.godot.gates", "gd_load")
                if self.gd_load is None:
                    self.plan.append((self.name, _godot_missing("gd-load")))
                else:
                    self.plan.append(
                        (self.name, self.gd_load(self.root, base=None, timeout=self.timeout))
                    )
            elif self.name == "file-cap":
                self.kw = {}
                if self._base_for(self.name) is not None:
                    self.kw["baseline_base"] = self._base_for(self.name)
                if self._change_for(self.name) is not None:
                    self.kw["change_base"] = self._change_for(self.name)
                self.plan.append((self.name, file_cap(self.root, **self.kw)))
            elif self.name == "floor-check":
                self.plan.append((self.name, floor_check(self.root)))
            elif self.name == "word-ban":
                self.plan.append((self.name, word_ban(self.root, None)))
            elif self.name == "load-graph":
                self.plan.append((self.name, load_graph(self.root)))
            elif self.name == "docs-size":
                self.kw = {}
                if self._base_for(self.name) is not None:
                    self.kw["baseline_base"] = self._base_for(self.name)
                if self._change_for(self.name) is not None:
                    self.kw["change_base"] = self._change_for(self.name)
                if self.rules is None:
                    self.plan.append((self.name, docs_size(self.root, **self.kw)))
                else:
                    self.entry = self.rules["docs-size"]
                    self.plan.append(
                        (
                            self.name,
                            docs_size(
                                self.root,
                                limit=self.entry["limit"],
                                tiers=self.entry["tiers"],
                                components=self.entry["components"],
                                **self.kw,
                            ),
                        )
                    )
            elif self.name == "contracts":
                self.plan.append((self.name, contracts_check(self.registry)))
            elif self.name == "catalogs":
                self.plan.append((self.name, catalogs_check(self.root, self.registry)))
            elif self.name == "conditional-deps":
                self.plan.append(
                    (self.name, conditional_deps_check(self.root))
                )
            elif self.name == "diff-drift":
                self.plan.append(
                    (
                        self.name,
                        diff_drift(
                            self.root,
                            range_spec=None,
                            allow=self.rules["diff-drift"]["allow"]
                            if self.rules is not None
                            else (),
                        ),
                    )
                )
            elif self.name == "diff-claim":
                self.plan.append((self.name, diff_claim(self.root, range_spec=None)))
            elif self.name == "diff-stale":
                self.plan.append((self.name, diff_stale(self.root, range_spec=None)))
            elif self.name == "selftests":
                self.plan.append((self.name, selftests_run(self.root, timeout=self.timeout)))

        self.case_outcomes: list[CaseOutcome] = []
        self.case_problem = ""
        if self.addressed:
            self.live = [case for case in self.addressed if case.state == "live"]
            self.to_run = [c for c in self.live if not c.exclusive] + [
                c for c in self.live if c.exclusive
            ]
            self.to_record = [case for case in self.addressed if case.state != "live"]
            self.case_outcomes, self.case_problem = execute_cases(
                self.root,
                self.to_run,
                self.to_record,
                registry=self.registry,
                rules=self.rules,
                timeout=self.timeout,
                range_spec=None,
                main_root=None,
            )
            if self.case_problem and not self.case_outcomes:
                self.result = _refusal(
                    self.address,
                    [
                        "prove: the addressed cases could not be "
                        "run; no case verdicts were recorded.",
                        f"FAIL\t{self.case_problem}",
                    ],
                    "case-run-unrecorded",
                )
                return True

        self.gate_note = [
            f"check {name}: not run — the runtime gates need --gates "
            "(the operator's say-so for a runtime gate); naming the "
            "gate's address selects it but does not switch it on"
            for name in self.unrun_gates
        ]
        if not self.plan and not self.case_outcomes:
            self.lines = [
                f"prove: address {self.address} resolves in the tree's "
                "routes, but no prove work stands at it — no check's "
                "or case's verdict carries the address, so nothing "
                "was run.",
                *self.gate_note,
            ]
            self.result = Found(
                lines=self.lines,
                status="INFO",
                fields={"address": self.address, "checks": 0, "cases": 0},
            )
            return True

        self.lines = [
            f"prove: address {self.address} — {len(self.plan)} check(s) and "
            f"{len(self.addressed)} case(s) stand at it; no change set read"
        ]
        return False
