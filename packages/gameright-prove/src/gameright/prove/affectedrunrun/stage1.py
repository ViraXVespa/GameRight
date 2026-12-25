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


class _AffectedRunStage1:
    def _stage1(self) -> bool:
        self.decl, self.problem = load_declaration(self.root)
        if self.problem:
            self.result = Found(lines=[self.problem], status="FAIL", fields={"error": "affected-declaration"})
            return True
        if self.emit_ci is not None:
            self.platform = platformfact.recorded_platform(self.root)
            try:
                platformfact.runner_form(self.platform)
            except ValueError as exc:
                self.result = Found(
                    lines=[str(self.exc)],
                    status="FAIL",
                    fields={"error": "affected-ci-platform"},
                )
                return True
            self.target = self.root / self.emit_ci
            self.target.parent.mkdir(parents=True, exist_ok=True)
            self.target.write_text(
                render_ci_workflow(self.decl, self.platform, discover_default_branch(self.root)),
                encoding="utf-8",
            )
            self.result = Found(
                lines=[f"affected: wrote the generated CI surface to {self.emit_ci} "
                       f"({len(self.decl.guards)} guard job(s) declared)."],
                status="PASS",
                fields={"emit_ci": self.emit_ci, "guards": sorted(self.decl.guards)},
            )
            return True
        if self.files_arg:
            self.files = sorted(f.strip() for f in self.files_arg.split(",") if f.strip())
            self.problem = ""
        else:
            self.files, self.problem = changed_files(self.root, self.base)
        if self.problem:
            self.result = Found(lines=[f"affected: {self.problem}"], status="FAIL", fields={"error": "changed-files"})
            return True
        if self.misses:
            # The main-side miss read (issue #1563): the change
            # set is the range since the last full run (the
            # caller's --base), its PR selection is what the
            # merged changes were judged by, and a suite the full
            # run failed that stands outside that selection is a
            # selection miss — the keying's defect, named against
            # the map. The read is a report: the full run's own
            # verdict already carries the failure.
            self.selection = select_affected(self.root, self.decl, self.files, pr=True)
            self.run_suites, self._affected_suites, self._always, self._touched = _plan_figures(self.decl, self.selection)
            self.failed = sorted(
                {s.strip() for s in (self.failed_suites or "").split(",") if s.strip()}
            )
            self.miss_list = [s for s in self.failed if s not in self.run_suites]
            self.lines = [
                f"affected: miss read over {len(self.files)} changed file(s): the merged "
                f"range's selection ran {len(self.run_suites)} suite(s); "
                f"{len(self.failed)} suite(s) failed on main."
            ]
            for self.suite in self.miss_list:
                self.lines.append(
                    f"  selection miss: {self.suite} — failed on main, and the range's "
                    "selection never ran it: a selection defect against the "
                    "keying (design/affected.yaml, design/routes.yaml), not "
                    "against the change that landed."
                )
            if not self.miss_list:
                self.lines.append(
                    "  no selection misses: every failing suite stood inside "
                    "the selection that judged its change."
                )
            if self.misses_out is not None:
                self.target = _resolve_out(self.root, self.misses_out)
                self.target.parent.mkdir(parents=True, exist_ok=True)
                self.target.write_text(
                    "".join(f"{s}\n" for s in self.miss_list), encoding="utf-8"
                )
            self.result = Found(
                lines=self.lines,
                status="PASS",
                fields={
                    "misses": self.miss_list,
                    "failed_suites": self.failed,
                    "run_suites": self.run_suites,
                    "changed": self.files,
                },
            )
            return True
        if self.guard is not None:
            if self.guard not in self.decl.guards:
                self.known = ", ".join(sorted(self.decl.guards)) or "none declared"
                self.result = Found(
                    lines=[f"affected: unknown guard {self.guard!r} (declared: {self.known}). "
                           f"Declare it under guards: in {AFFECTED_FILE}."],
                    status="FAIL",
                    fields={"error": "unknown-guard"},
                )
                return True
            self.needed = guard_needed(self.decl, self.guard, self.files)
            self.result = Found(
                lines=["true" if self.needed else "false"],
                status="PASS",
                fields={"guard": self.guard, "needed": self.needed, "changed": len(self.files)},
            )
            return True
        if self.guards:
            self.needed = needed_guards(self.decl, self.files)
            self.result = Found(
                lines=self.needed,
                status="PASS",
                fields={"guards": self.needed, "changed": len(self.files)},
            )
            return True
        if self.e2e:
            self.needed = e2e_needed(self.decl, self.files)
            self.result = Found(
                lines=["true" if self.needed else "false"],
                status="PASS",
                fields={"e2e_needed": self.needed, "changed": self.files},
            )
            return True
        self.every = all_test_files(self.root, self.decl)
        if not self.every:
            self.result = Found(
                lines=[f"affected: no tests stand under this tree's test roots "
                       f"({', '.join(self.decl.test_roots)}), so there is nothing to select."],
                status="INFO",
                fields={"selected": 0, "changed": len(self.files)},
            )
            return True
        if self.all_tests:
            self.selection = Selection({t: "--all: the whole suite" for t in self.every}, True, "--all", self.files)
        else:
            self.selection = select_affected(self.root, self.decl, self.files, pr=self.pr)
        self.modules = sorted(test_module(t) for t in self.selection.selected)
        return False
