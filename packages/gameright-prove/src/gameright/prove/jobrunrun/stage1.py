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


class _ProveJobRunStage1:
    def _stage1(self) -> bool:
        self.bad = _negative_timeout(self.timeout)
        if self.bad is not None:
            self.result = self.bad
            return True
        if not self.root.is_dir():
            self.result = _missing_root(self.root, "an address's work")
            return True
        self.door, self.dot, self.job_name = self.address.partition(".")
        if not self.door or (self.dot and (not self.job_name or "." in self.job_name)):
            self.result = _refusal(
                self.address,
                [
                    f"{self.address!r} is not an address: an address is a "
                    "door, or a door and its job joined by one dot "
                    "(door.job) — the form design/routes.yaml states "
                    "and `gameright look route --job` resolves. "
                    "Nothing was run.",
                ],
                "malformed-address",
            )
            return True
        self.data, self.problem = read_routes(self.root / ROUTES_FILE)
        self.doors = self.data.get("doors") if isinstance(self.data, dict) else None
        if self.problem or not isinstance(self.doors, dict):
            self.result = _refusal(
                self.address,
                [
                    "prove: the tree's routes could not be read, so "
                    "no address stands in it; no work was run.",
                    f"FAIL\t{self.problem or 'design/routes.yaml carries no doors mapping'}",
                ],
                "routes-unusable",
            )
            return True
        self.spec = self.doors.get(self.door)
        if not isinstance(self.spec, dict):
            self.result = _refusal(
                self.address,
                [
                    f"no door named {self.door!r} stands in the tree's "
                    "routes (design/routes.yaml) — the doors are: "
                    f"{', '.join(self.doors)}. Nothing was run.",
                ],
                "no-such-door",
            )
            return True
        self.jobs, self.jobs_problem = routes_jobs(self.spec)
        if self.jobs_problem:
            self.result = _refusal(
                self.address,
                [
                    f"the {self.door!r} door's jobs could not be read: "
                    f"{self.jobs_problem}. Nothing was run.",
                ],
                "jobs-unusable",
            )
            return True
        if self.job_name and self.job_name not in self.jobs:
            self.standing = (
                f"its jobs are: {', '.join(self.jobs)}"
                if self.jobs
                else "it states no jobs"
            )
            self.result = _refusal(
                self.address,
                [
                    f"no job named {self.job_name!r} stands under the "
                    f"{self.door!r} door in the tree's routes — {self.standing}. "
                    "Nothing was run.",
                ],
                "no-such-job",
            )
            return True

        self.rules, self.rules_problem = prove_ruleset(self.root)
        if self.rules_problem:
            self.result = _refusal(
                self.address,
                [
                    "prove: the tree's prove ruleset could not be "
                    "used; no work was run.",
                    f"FAIL\t{self.rules_problem}",
                ],
                "prove-rules-unusable",
            )
            return True
        self.universe, self._declared, self.cases_problem = case_universe(self.root)
        if self.cases_problem:
            self.result = _refusal(
                self.address,
                [
                    "prove: the tree's prove cases could not be "
                    "used; no work was run.",
                    f"FAIL\t{self.cases_problem}",
                ],
                "prove-cases-unusable",
            )
            return True


        self.join = routes_join(self.root)
        self.jobs_by_door = routes_jobs_by_door(self.root)
        self.addresses_by_check = check_addresses(self.join, self.jobs_by_door)
        self.selected = [
            name
            for name in PROVE_CHECK_NAMES
            if any(self._at(stamp) for stamp in self.addresses_by_check.get(name, ()))
        ]
        self.cases = list(self.universe) if self.universe is not None else []
        self.addresses_by_case = {
            case.id: case_addresses(case, self.join, self.jobs_by_door) for case in self.cases
        }
        self.addressed = [
            case
            for case in self.cases
            if any(self._at(stamp) for stamp in self.addresses_by_case[case.id])
        ]

        self.registry = self.registry if self.registry is not None else load_registry()



        self.plan: list[tuple[str, Found]] = []
        self.unrun_gates: list[str] = []
        return False
