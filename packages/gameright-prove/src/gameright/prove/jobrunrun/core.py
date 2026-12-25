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
from .stage1 import _ProveJobRunStage1
from .stage2 import _ProveJobRunStage2
from .stage3 import _ProveJobRunStage3


class _ProveJobRun(_ProveJobRunStage1, _ProveJobRunStage2, _ProveJobRunStage3):
    """Run the prove work standing at one address.

    ``address`` is a ``door.job`` from the tree's
    design/routes.yaml, or a bare ``door`` for every address
    under it. The checks whose verdicts carry the address
    run in the umbrella's standing order; the cases whose
    verdicts carry it run after them, live ones in universe
    order with exclusive cases last, the rest recorded
    skipped in the ledger like any run's."""
    def __init__(self, 
        root: Path,
        address: str,
        *,
        registry: Registry | None = None,
        timeout: int = 120,
        gates: bool = False,
    ):
        self.root = root
        self.address = address
        self.registry = registry
        self.timeout = timeout
        self.gates = gates
        self.result = None


    def _at(self, stamp: str) -> bool:
        if self.job_name:
            return stamp == self.address
        return stamp == self.door or stamp.startswith(self.door + ".")

    def _base_for(self, name: str) -> str | None:
        if self.rules is not None:
            return self.rules[name]["baseline_base"]
        return None

    def _change_for(self, name: str) -> str | None:
        if self.rules is not None:
            return self.rules[name]["change_base"]
        return None

    def execute(self):
        for stage in (self._stage1, self._stage2, self._stage3):
            if stage():
                return self.result
        return self.result
