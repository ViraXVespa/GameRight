from __future__ import annotations
from ..filecap import (
    FILE_CAP_BASELINE,
    FILE_CAP_BYTES,
    Found,
    Path,
    _baseline_fields,
    _baseline_lines,
    _baseline_split,
    _change_baseline_lines,
    _change_component_baseline_lines,
    _change_dupe_baseline_lines,
    _component_baseline_fields,
    _component_baseline_lines,
    _dupe_baseline_fields,
    _dupe_baseline_lines,
    _dupe_split,
    _load_cap_baseline,
    _missing_root,
    _raise_refusal_remedy,
    _rel,
    _typed_files,
    _write_cap_baseline,
    _write_cap_baseline_at_landing,
    band_floor,
    baseline_base_problems,
    change_baseline,
    code_roots,
    file_components,
    file_types,
    fnmatch,
    landing_claims,
    repo_files,
)


class _FileCapRunStage4:
    def _stage4(self) -> bool:
        if self.change_base is not None:
            (
                self._change_state,
                self.recorded,
                self.recorded_dupes,
                self.recorded_components,
                self.change_claim_problems,
                self.change_problem,
            ) = change_baseline(
                self.root, self.baseline_rel, self.change_base, dupes=True,
                measured=self.sized,
                component_members=(
                    None if self.sliced else self.component_members
                ),
            )
            if self.change_problem:
                self.result = Found(
                    lines=[self.header] + self.lines + [self.change_problem],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "change-baseline-unreadable",
                        "baseline": self.baseline_rel,
                        "change_base": self.change_base,
                    },
                )
                return True
        elif self.baseline_rel and not self.sliced:
            self.recorded, self.recorded_dupes, self.recorded_components, self.problem = (
                _load_cap_baseline(self.root, self.baseline_rel)
            )
            if self.problem:
                self.result = Found(
                    lines=[
                        f"file-cap: the size baseline could not be used: {self.problem}",
                        "Fix the baseline file or remove it; the standing "
                        "debt was not judged against it.",
                    ],
                    status="FAIL",
                    fields={"error": "size-baseline-unreadable", "checked": self.checked},
                )
                return True
        if self.sliced and self.baseline_rel and (self.root / self.baseline_rel).is_file():
            self.lines.append(
                f"baseline: {self.baseline_rel} stands but was not consulted — "
                "a --type/--limit run judges a slice, and the baseline "
                "records the whole standing debt"
            )
        self.base_problems: list[str] = []
        if self.baseline_base is not None:
            self.base_problems = baseline_base_problems(
                self.root, self.baseline_rel, self.baseline_base
            )
        if self.recorded is None:
            self.problems = len(self.over_rows) + len(self.dupe_rows) + len(self.base_problems)
            if self.base_problems:
                self.lines += self.base_problems
                self.fields = {**self.fields, "baseline_base_problems": len(self.base_problems)}
            if self.change_base is not None:
                self.fields = {**self.fields, "change_base": self.change_base}
            self.result = Found(
                lines=[self.header] + self.lines,
                status="FAIL" if self.problems else "PASS",
                fields=self.fields,
            )
            return True
        self.standing, self.new, self.grown, self.stale = _baseline_split(self.over_map, self.recorded, self.sized)
        if self.change_base is not None:
            self.lines += _change_baseline_lines(
                "file-cap", self.baseline_rel, self.change_base, self.recorded,
                self.standing, self.new, self.grown, self.stale, self.sized,
            )
        else:
            self.lines += _baseline_lines(
                "file-cap", self.baseline_rel, self.recorded, self.standing, self.new, self.grown, self.stale, self.sized
            )
        self.d_standing, self.d_new, self.d_grown, self.d_stale = _dupe_split(self.dupe_map, self.recorded_dupes)
        if self.recorded_dupes or self.dupe_map:
            if self.change_base is not None:
                self.lines += _change_dupe_baseline_lines(
                    "file-cap",
                    self.baseline_rel,
                    self.change_base,
                    self.recorded_dupes,
                    self.d_standing,
                    self.d_new,
                    self.d_grown,
                    self.d_stale,
                    self.dupe_map,
                )
            else:
                self.lines += _dupe_baseline_lines(
                    "file-cap",
                    self.baseline_rel,
                    self.recorded_dupes,
                    self.d_standing,
                    self.d_new,
                    self.d_grown,
                    self.d_stale,
                    self.dupe_map,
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
                    "file-cap",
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
                    "file-cap",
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
        # In the change form the movement is measurement, never
        # the head's failure (issue #2841, GR #2675's design):
        # new, grown and stale alike stand in the lines above
        # as the weekly consolidation act's working list, and
        # claims are that act's to write, not a change's. The
        # one failure the form carries is the claims' form —
        # the problems in the records the change itself
        # carries, computed by the change judgement above.
        # The chain's verdict stands in the bare form, a
        # landing-act signal on main. (Stale was already
        # untaxed here, issue #873; the cure carries the same
        # standing to the whole movement.)
        if self.change_base is not None:
            self.problems = len(self.change_claim_problems)
        else:
            self.problems = (
                len(self.new) + len(self.grown)
                + len(self.d_new) + len(self.d_grown)
                + len(self.c_new) + len(self.c_grown)
                + len(self.stale) + len(self.d_stale) + len(self.c_stale)
                + len(self.base_problems)
                + len(self.change_claim_problems)
            )
        self.fields = _baseline_fields(self.fields, self.baseline_rel, self.standing, self.new, self.grown, self.stale)
        self.fields = _dupe_baseline_fields(self.fields, self.d_standing, self.d_new, self.d_grown, self.d_stale)
        if self.recorded_components or self.component_totals:
            self.fields = _component_baseline_fields(
                self.fields, self.c_standing, self.c_new, self.c_grown, self.c_stale
            )
        if self.base_problems:
            self.fields["baseline_base_problems"] = len(self.base_problems)
        return False
