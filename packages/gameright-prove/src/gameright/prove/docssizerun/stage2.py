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


class _DocsSizeRunStage2:
    def _stage2(self) -> bool:
        if self.change_base is not None:
            if self.save_baseline:
                self.result = Found(
                    lines=self.lines + [
                        "--change-base judges a change against the "
                        "base's baseline; --save-baseline writes this "
                        "tree's baseline. The two do not join: the "
                        "save is a banking act, the change judgement "
                        "banks nothing. Drop one of the two. Nothing "
                        "was judged or written."
                    ],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "change-base-with-save",
                        "change_base": self.change_base,
                    },
                )
                return True
            if self.baseline_base is not None:
                self.result = Found(
                    lines=self.lines + [
                        "--change-base anchors the judgement on the "
                        "base's baseline and reads this tree's file "
                        "as claims; --baseline-base judges this "
                        "tree's file against a ref. The two anchors "
                        "do not join. Drop one of the two. Nothing "
                        "was judged."
                    ],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "change-base-with-baseline-base",
                        "change_base": self.change_base,
                    },
                )
                return True
            if self.baseline is not None and not self.baseline:
                self.result = Found(
                    lines=self.lines + [
                        "--change-base judges the change against "
                        "the baseline at the base ref, but the "
                        "baseline is disabled here (--baseline \"\"), "
                        "so there is no baseline judgement for it to "
                        "anchor. Drop one of the two. Nothing was "
                        "judged."
                    ],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "change-base-without-baseline",
                        "change_base": self.change_base,
                    },
                )
                return True
        return False
