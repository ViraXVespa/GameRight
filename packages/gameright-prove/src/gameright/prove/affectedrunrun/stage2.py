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


class _AffectedRunStage2:
    def _stage2(self) -> bool:
        self.lines = [
            f"affected: {len(self.files)} changed file(s), {len(self.modules)} of "
            f"{len(self.every)} test(s) selected"
            + (" (the whole suite)" if self.selection.full_suite else "")
            + (" (PR selection: affected + always-run)" if self.pr and not self.all_tests else "")
            + "."
        ]
        if self.selection.full_reason:
            self.lines.append(f"  derivation: {self.selection.full_reason}")
        if self.decl.nested_trees:
            self.lines.append(
                "  scope: nested trees stand in this tree ("
                + ", ".join(self.decl.nested_trees)
                + "); their tests are their own and are not selected."
            )
        for self.rel in sorted(self.selection.selected):
            self.lines.append(f"  {test_module(self.rel)} — {self.selection.selected[self.rel]}")
        if not self.modules:
            self.lines.append("  (no unit tests touch this change; the guards and the always-run set are its verdict)")
        # The RESULT fields carry the selection as a count, never
        # the list (issue #1554): the list itself, each module with
        # its derivation, stands in the body lines above.
        self.fields = {
            "selected": len(self.modules),
            "full_suite": self.selection.full_suite,
            "changed": len(self.files),
        }
        if self.pr and not self.all_tests:
            # The run plan and its precision (issue #1563),
            # stated at suite grain in bounded lines: counts and
            # the suites' own names (a tree's suites are few),
            # never the selected files' list — that list is the
            # lines above, and the figure is what a reader judges
            # the plan by.
            self.run_suites, self.affected_suites, self.always, self.touched_suites = _plan_figures(
                self.decl, self.selection
            )
            self.on_target = [s for s in self.affected_suites if s in self.touched_suites]
            self.covered = [s for s in self.touched_suites if s in self.run_suites]
            self.lines.append(
                f"affected: run plan — {len(self.run_suites)} of {len(self.decl.test_roots)} "
                f"suite(s) run ({len(self.affected_suites)} selected by the change, "
                f"{len(self.always)} always-run)."
            )
            for self.suite in self.run_suites:
                self.keying = (
                    "always-run" if self.suite in self.always else "selected by the change"
                )
                self.lines.append(f"  suite: {self.suite} — {self.keying}")
            if self.affected_suites:
                self.lines.append(
                    f"affected: precision — {len(self.on_target)} of "
                    f"{len(self.affected_suites)} selected suite(s) touch the change; "
                    f"coverage — {len(self.covered)} of {len(self.touched_suites)} touched "
                    "suite(s) run."
                )
            else:
                self.lines.append(
                    "affected: precision — the change itself selected no suite; "
                    f"coverage — {len(self.covered)} of {len(self.touched_suites)} touched "
                    "suite(s) run."
                )
            self.fields["suites"] = self.run_suites
            self.fields["suites_affected"] = self.affected_suites
            self.fields["suites_always"] = self.always
            self.fields["suites_touched"] = self.touched_suites
            self.fields["precision"] = (
                [len(self.on_target), len(self.affected_suites)] if self.affected_suites else None
            )
            self.fields["coverage"] = (
                [len(self.covered), len(self.touched_suites)] if self.touched_suites else None
            )
            if self.suites_out is not None:
                self.target = _resolve_out(self.root, self.suites_out)
                self.target.parent.mkdir(parents=True, exist_ok=True)
                self.target.write_text(
                    "".join(f"{s}\n" for s in self.run_suites), encoding="utf-8"
                )
        return False
