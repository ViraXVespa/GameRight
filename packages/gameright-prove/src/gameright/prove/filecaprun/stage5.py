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


class _FileCapRunStage5:
    def _stage5(self) -> bool:
        if self.change_base is not None:
            self.fields["change_base"] = self.change_base
            if self.change_claim_problems:
                self.fields["change_claim_problems"] = len(self.change_claim_problems)
        self.result = Found(
            lines=[self.header] + self.lines,
            status="FAIL" if self.problems else "PASS",
            fields=self.fields,
        )
        return False
