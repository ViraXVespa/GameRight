from __future__ import annotations
from ..docssize import (
    DOCS_BASELINE,
    DOCS_SIZE_BYTES,
    Found,
    Path,
    _baseline_fields,
    _baseline_lines,
    _baseline_split,
    _change_baseline_lines,
    _change_component_baseline_lines,
    _component_baseline_fields,
    _component_baseline_lines,
    _doc_files,
    _doc_tier,
    _load_size_baseline,
    _missing_root,
    _rel,
    _write_size_baseline,
    _write_size_baseline_at_landing,
    baseline_base_problems,
    change_baseline,
    fnmatch,
    landing_claims,
)


class _DocsSizeRunStage4:
    def _stage4(self) -> bool:
        if self.change_base is not None:
            (
                self._change_state,
                self.recorded,
                self._change_dupes,
                self.recorded_components,
                self.change_claim_problems,
                self.change_problem,
            ) = change_baseline(
                self.root, self.baseline_rel, self.change_base, dupes=False,
                measured=self.measured,
                component_members=self.component_members,
            )
            if self.change_problem:
                self.result = Found(
                    lines=self.lines + [self.change_problem],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "change-baseline-unreadable",
                        "baseline": self.baseline_rel,
                        "change_base": self.change_base,
                    },
                )
                return True
        elif self.baseline_rel:
            self.recorded, self.recorded_components, self.problem = _load_size_baseline(
                self.root, self.baseline_rel
            )
            if self.problem:
                self.result = Found(
                    lines=[
                        f"docs-size: the size baseline could not be used: {self.problem}",
                        "Fix the baseline file or remove it; the standing "
                        "debt was not judged against it.",
                    ],
                    status="FAIL",
                    fields={"error": "size-baseline-unreadable", "files": len(self.files)},
                )
                return True
        self.base_problems: list[str] = []
        if self.baseline_base is not None:
            self.base_problems = baseline_base_problems(
                self.root, self.baseline_rel, self.baseline_base
            )
        if self.recorded is None:
            self.bare_fields = dict(self.fields)
            if self.base_problems:
                self.bare_fields["baseline_base_problems"] = len(self.base_problems)
            if self.change_base is not None:
                self.bare_fields["change_base"] = self.change_base
            self.result = Found(
                lines=self.lines + self.base_problems,
                status="FAIL" if (self.over_rows or self.base_problems) else "PASS",
                fields=self.bare_fields,
            )
            return True
        self.standing, self.new, self.grown, self.stale = _baseline_split(self.over_map, self.recorded, self.measured)
        if self.change_base is not None:
            self.lines += _change_baseline_lines(
                "docs-size", self.baseline_rel, self.change_base, self.recorded,
                self.standing, self.new, self.grown, self.stale, self.measured,
            )
        else:
            self.lines += _baseline_lines(
                "docs-size", self.baseline_rel, self.recorded, self.standing, self.new, self.grown, self.stale, self.measured
            )
        self.c_standing: dict[str, int] = {}
        self.c_new: dict[str, int] = {}
        self.c_grown: dict[str, int] = {}
        self.c_stale: dict[str, int] = {}
        if self.recorded_components or self.component_totals:
            self.c_standing, self.c_new, self.c_grown, self.c_stale = _baseline_split(
                self.component_totals, self.recorded_components or {}
            )
            if self.change_base is not None:
                self.lines += _change_component_baseline_lines(
                    "docs-size",
                    self.baseline_rel,
                    self.change_base,
                    self.recorded_components or {},
                    self.c_standing,
                    self.c_new,
                    self.c_grown,
                    self.c_stale,
                    self.component_totals,
                )
            else:
                self.lines += _component_baseline_lines(
                    "docs-size",
                    self.baseline_rel,
                    self.recorded_components or {},
                    self.c_standing,
                    self.c_new,
                    self.c_grown,
                    self.c_stale,
                    self.component_totals,
                )
        self.lines += self.base_problems
        self.lines += self.change_claim_problems
        self.judged_fields = _baseline_fields(
            self.fields, self.baseline_rel, self.standing, self.new, self.grown, self.stale
        )
        if self.recorded_components or self.component_totals:
            self.judged_fields = _component_baseline_fields(
                self.judged_fields, self.c_standing, self.c_new, self.c_grown, self.c_stale
            )
        if self.base_problems:
            self.judged_fields["baseline_base_problems"] = len(self.base_problems)
        if self.change_base is not None:
            self.judged_fields["change_base"] = self.change_base
            if self.change_claim_problems:
                self.judged_fields["change_claim_problems"] = len(self.change_claim_problems)
        # In the change form stale is reported, never taxed (issue
        # #873): the shrink banks at landing, so only the change's
        # own debt — new, grown, and claims its records do not
        # cover — fails the run.
        self.failed = bool(
            self.new or self.grown or self.c_new or self.c_grown
            or self.base_problems or self.change_claim_problems
        )
        if self.change_base is None:
            self.failed = self.failed or bool(self.stale or self.c_stale)
        self.result = Found(
            lines=self.lines,
            status="FAIL" if self.failed else "PASS",
            fields=self.judged_fields,
        )
        return False
