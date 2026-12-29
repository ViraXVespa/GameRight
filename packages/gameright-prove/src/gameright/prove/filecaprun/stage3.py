from __future__ import annotations
from .. import baselinerecords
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


class _FileCapRunStage3:
    def _stage3(self) -> bool:
        if self.save_baseline:
            self.defect: list[str] = []
            if self.landing_with is not None:
                self.claims, self.problem = landing_claims(
                    self.root, self.save_baseline, self.landing_with
                )
                if self.problem:
                    self.result = Found(
                        lines=[self.header] + self.lines + [self.problem],
                        status="FAIL",
                        fields={
                            **self.fields,
                            "error": "landing-claims-unreadable",
                            "baseline": self.save_baseline,
                            "landing_with": self.landing_with,
                        },
                    )
                    return True
                self.refused, self.defect = _write_cap_baseline_at_landing(
                    self.root, self.save_baseline, self.over_map, self.dupe_map, self.claims,
                    allowance=self.allow_raise,
                    components=None if self.sliced else self.component_totals,
                    measured=self.sized,
                    component_members=(
                        None if self.sliced else self.component_members
                    ),
                )
            else:
                self.refused = _write_cap_baseline(
                    self.root, self.save_baseline, self.over_map, self.dupe_map,
                    allowance=self.allow_raise,
                    components=None if self.sliced else self.component_totals,
                    measured=self.sized,
                    component_members=(
                        None if self.sliced else self.component_members
                    ),
                )
            if self.defect:
                self.result = Found(
                    lines=[self.header] + self.lines + self.defect + ["Nothing was written."],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "landing-derivation-not-idempotent",
                        "baseline": self.save_baseline,
                        "landing_with": self.landing_with,
                    },
                )
                return True
            if self.refused:
                self.result = Found(
                    lines=[self.header] + self.lines + self.refused + ["Nothing was written."],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "baseline-raise-refused",
                        "baseline": self.save_baseline,
                        "remedy": _raise_refusal_remedy(self.allow_raise),
                    },
                )
                return True
            # The written baseline's own count of size entries —
            # the tracked universe (issue #924) can stand wider
            # than the over map, and the report names what was
            # written, read back from the file itself.
            self.written_sizes, self._w_dupes, self._w_comps, self._w_problem = (
                _load_cap_baseline(self.root, self.save_baseline)
            )
            self.written = len(self.written_sizes or {})
            if self._w_problem:
                # The read-back is the save's verification:
                # a written baseline that cannot be read
                # back does not stand as recorded, and a
                # save that reported PASS over it would
                # report success without record (issue
                # #2550). The problem is the save's stated
                # refusal, in the judge's own error name
                # for the condition.
                self.result = Found(
                    lines=[self.header] + self.lines + [
                        f"file-cap: the size baseline this save "
                        f"wrote could not be read back: "
                        f"{self._w_problem}",
                        "The save does not stand as recorded; "
                        "nothing it wrote is verified.",
                    ],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "size-baseline-unreadable",
                        "baseline": self.save_baseline,
                    },
                )
                return True
            if self.landing_with is not None:
                self.lines.append(
                    f"baseline: re-derived at landing with "
                    f"{self.landing_with} — wrote {self.written} standing "
                    f"file(s) and {len(self.dupe_map)} duplicate "
                    f"basename(s) to {self.save_baseline} from the merged "
                    "tree's measurements, judged against the two "
                    "landings' recorded claims, and verified "
                    "idempotent before writing"
                    + (
                        f"; {len(self.component_totals)} component "
                        "total(s) banked with them"
                        if self.component_totals
                        else ""
                    )
                )
                self.result = Found(
                    lines=[self.header] + self.lines,
                    status="PASS",
                    fields={
                        **self.fields,
                        "baseline": self.save_baseline,
                        "baselined": self.written,
                        "dupes_baselined": len(self.dupe_map),
                        "landing_with": self.landing_with,
                    },
                )
                return True
            if baselinerecords.records_stand(self.root, self.save_baseline):
                self.lines.append(
                    f"baseline: claimed {self.written} standing "
                    f"file(s) and {len(self.dupe_map)} duplicate "
                    f"basename(s) for {self.save_baseline} — the "
                    "claims stand unchained and chain at the "
                    "landing; no baseline file was written"
                    + (
                        f"; {len(self.component_totals)} component "
                        "total(s) claimed with them"
                        if self.component_totals
                        else ""
                    )
                )
            else:
                self.lines.append(
                    f"baseline: wrote {self.written} standing file(s) and "
                    f"{len(self.dupe_map)} duplicate basename(s) "
                    f"to {self.save_baseline}"
                    + (
                        f"; {len(self.component_totals)} component total(s) "
                        "banked with them"
                        if self.component_totals
                        else ""
                    )
                )
            self.result = Found(
                lines=[self.header] + self.lines,
                status="PASS",
                fields={
                    **self.fields,
                    "baseline": self.save_baseline,
                    "baselined": self.written,
                    "dupes_baselined": len(self.dupe_map),
                },
            )
            return True
        self.baseline_rel = FILE_CAP_BASELINE if self.baseline is None else self.baseline
        if self.baseline_base is not None and not self.baseline_rel:
            self.result = Found(
                lines=[self.header] + [
                    "--baseline-base judges the standing baseline "
                    "against a git ref, but the baseline is disabled "
                    "here (--baseline \"\"), so there is no baseline "
                    "judgement for it to join. Drop one of the two. "
                    "Nothing was judged."
                ],
                status="FAIL",
                fields={"error": "baseline-base-without-baseline"},
            )
            return True
        if self.baseline_base is not None and self.sliced:
            self.result = Found(
                lines=[self.header] + [
                    "--baseline-base judges the whole standing "
                    "baseline, and a --type/--limit run judges a "
                    "slice of the tree — the two do not join. Re-run "
                    "without --type/--limit. Nothing was judged."
                ],
                status="FAIL",
                fields={"error": "baseline-base-with-slice"},
            )
            return True
        self.recorded = None
        self.recorded_dupes = None
        self.recorded_components = None
        self.change_claim_problems: list[str] = []
        return False
