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


class _ProveDiffRunStage1:
    def _stage1(self) -> bool:
        self.bad = _negative_timeout(self.timeout)
        if self.bad is not None:
            self.result = self.bad
            return True
        if not self.root.is_dir():
            self.result = _missing_root(self.root, "a change set")
            return True
        if self.case_id is not None and self.job is not None:
            self.result = Found(
                lines=[
                    "--case and --job name two different runs: one "
                    "case by its name, or the work standing at one "
                    "address. Supply one selector. Nothing was run.",
                ],
                status="FAIL",
                fields={"case": self.case_id, "address": self.job, "error": "two-selectors"},
            )
            return True
        if self.job is not None:
            from ..jobrun import prove_job

            self.result = self.prove_job(
                self.root, self.job, registry=self.registry, timeout=self.timeout, gates=self.gates
            )
            return True
        if self.case_id is not None:
            self.result = run_one_case(self.root, self.case_id, registry=self.registry, timeout=self.timeout)
            return True
        self.code, self._, self._err = _git(self.root, "rev-parse", "--git-dir")
        if self.code != 0:
            self.result = Found(
                lines=[
                    f"{self.root} is not a git working tree.",
                    "Prove reads the change set from git; pass --root with a "
                    "repo checkout.",
                ],
                fields={"checks": 0},
            )
            return True
        self.changed = _changed_paths(self.root, self.range_spec)
        if self.changed is None:
            self.result = Found(
                lines=[
                    f"git could not read the range {self.range_spec!r} in {self.root}.",
                    "Pass --range with a range git understands (e.g. "
                    "origin/main...HEAD), or omit it for the working tree.",
                ],
                fields={"checks": 0},
            )
            return True
        if self.scope_paths is not None:
            # A scoped run (the re-gate's branch-side judgment, issue
            # #1544): the selection — triggers, case reach, the
            # always-run set's company — is made over the scoped
            # paths alone. The range still stands as the run's span:
            # the checks that read a range read the caller's span,
            # never a wider one the caller did not name.
            self.keep = set(self.scope_paths)
            self.changed = [path for path in self.changed if path in self.keep]

        self.rules, self.rules_problem = prove_ruleset(self.root)
        if self.rules_problem:
            # A ruleset the umbrella cannot read is refused here, in
            # plain words: running the default selection instead would
            # silently override the tree's own declaration, and running
            # a partial read would select checks the tree never chose.
            self.result = Found(
                lines=[
                    "prove: the tree's prove ruleset could not be used; "
                    "no checks were run.",
                    f"FAIL\t{self.rules_problem}",
                ],
                status="FAIL",
                fields={
                    "changed": len(self.changed),
                    "checks": 0,
                    "error": "prove-rules-unusable",
                },
            )
            return True

        self.universe, self.declared, self.cases_problem = case_universe(self.root)
        if self.cases_problem:
            # The cases declaration gets the ruleset's discipline:
            # an unreadable declaration refuses the run in plain
            # words rather than selecting over a partial read.
            self.result = Found(
                lines=[
                    "prove: the tree's prove cases could not be used; "
                    "no checks were run.",
                    f"FAIL\t{self.cases_problem}",
                ],
                status="FAIL",
                fields={
                    "changed": len(self.changed),
                    "checks": 0,
                    "error": "prove-cases-unusable",
                },
            )
            return True



        self.registry = self.registry if self.registry is not None else load_registry()
        self.has_gd = any(path.endswith(".gd") for path in self.changed)
        self.has_docs = any(
            path.startswith("design/") or path.endswith(".md") for path in self.changed
        )
        self.has_py = any(path.endswith(".py") for path in self.changed)
        return False
