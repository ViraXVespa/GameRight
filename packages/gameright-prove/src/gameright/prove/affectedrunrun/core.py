from __future__ import annotations
from ..affectedrun import (
    AFFECTED_FILE,
    Found,
    Path,
    Selection,
    _clip_line,
    _plan_figures,
    _resolve_out,
    all_test_files,
    changed_files,
    discover_default_branch,
    e2e_needed,
    guard_needed,
    load_declaration,
    needed_guards,
    parse_failure_blocks,
    platformfact,
    render_ci_workflow,
    run_selection,
    select_affected,
    test_module,
)
from .stage1 import _AffectedRunStage1
from .stage2 import _AffectedRunStage2
from .stage3 import _AffectedRunStage3


class _AffectedRun(_AffectedRunStage1, _AffectedRunStage2, _AffectedRunStage3):
    def __init__(self, 
        root: Path,
        *,
        base: str | None = None,
        files_arg: str | None = None,
        pr: bool = False,
        all_tests: bool = False,
        run: bool = False,
        guard: str | None = None,
        guards: bool = False,
        e2e: bool = False,
        emit_ci: str | None = None,
        suites_out: str | None = None,
        misses: bool = False,
        failed_suites: str | None = None,
        misses_out: str | None = None,
        timeout: int = 600,
    ):
        self.root = root
        self.base = base
        self.files_arg = files_arg
        self.pr = pr
        self.all_tests = all_tests
        self.run = run
        self.guard = guard
        self.guards = guards
        self.e2e = e2e
        self.emit_ci = emit_ci
        self.suites_out = suites_out
        self.misses = misses
        self.failed_suites = failed_suites
        self.misses_out = misses_out
        self.timeout = timeout
        self.result = None


    def execute(self):
        for stage in (self._stage1, self._stage2, self._stage3):
            if stage():
                return self.result
        return self.result
