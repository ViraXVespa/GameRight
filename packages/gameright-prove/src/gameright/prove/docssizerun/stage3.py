from __future__ import annotations
from .. import baselinerecords
from ..ruleset import prove_ruleset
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
    _landing_size_payload,
    _load_size_baseline,
    _missing_root,
    _rel,
    _store_baseline,
    _write_size_baseline,
    _write_size_baseline_at_landing,
    baseline_base_problems,
    change_baseline,
    change_claims,
    fnmatch,
    landing_claims,
)


class _DocsSizeRunStage3:
    def _stage3(self) -> bool:
        if self.save_baseline:
            self.defect: list[str] = []
            self.scoped_save = False
            if self.landing_with is not None:
                self.claims, self.problem = landing_claims(
                    self.root, self.save_baseline, self.landing_with
                )
                if self.problem:
                    self.result = Found(
                        lines=self.lines + [self.problem],
                        status="FAIL",
                        fields={
                            **self.fields,
                            "error": "landing-claims-unreadable",
                            "baseline": self.save_baseline,
                            "landing_with": self.landing_with,
                        },
                    )
                    return True
                self.refused, self.defect = _write_size_baseline_at_landing(
                    self.root, self.save_baseline, self.over_map, self.claims,
                    allowance=self.allow_raise,
                    components=self.component_totals,
                    measured=self.measured,
                    component_members=self.component_members,
                )
            elif self.whole_tree_save:
                # The whole-tree form, as in file-cap: it
                # stands only where the weekly consolidation
                # act's charter invokes it — the baselines
                # report's whole-population invocation
                # carries this flag, named by
                # --whole-tree-save (issues #2841, #2887).
                self.refused = _write_size_baseline(
                    self.root, self.save_baseline, self.over_map,
                    allowance=self.allow_raise,
                    components=self.component_totals,
                    measured=self.measured,
                    component_members=self.component_members,
                )
            else:
                # The scoped save (issue #2841), as in
                # file-cap: judged against the union of the
                # claims standing in this change, never the
                # whole tree's growth; the plain writer only
                # where no claim stands anywhere — an
                # introduction — or in the weekly act's
                # chartered course through the report's save.
                _rules, _rules_problem = prove_ruleset(self.root)
                _ref = (
                    _rules.get("docs-size", {}).get("change_base")
                    if _rules
                    else None
                )
                self.claims, self.problem = change_claims(
                    self.root, self.save_baseline, _ref
                )
                if self.problem:
                    self.result = Found(
                        lines=self.lines + [self.problem],
                        status="FAIL",
                        fields={
                            **self.fields,
                            "error": "change-claims-unreadable",
                            "baseline": self.save_baseline,
                        },
                    )
                    return True
                self.scoped_save = self.claims is not None
                if self.claims is None:
                    self.refused = _write_size_baseline(
                        self.root, self.save_baseline, self.over_map,
                        allowance=self.allow_raise,
                        components=self.component_totals,
                        measured=self.measured,
                        component_members=self.component_members,
                    )
                else:
                    # The derivation's computation with the
                    # in-branch store, as in file-cap: judged
                    # against the union, written as this
                    # change's claims; chaining stands at the
                    # landing.
                    _payload, self.refused, self.defect = (
                        _landing_size_payload(
                            self.save_baseline, self.claims,
                            self.over_map,
                            allowance=self.allow_raise,
                            components=self.component_totals,
                            measured=self.measured,
                            component_members=self.component_members,
                        )
                    )
                    if _payload is not None:
                        try:
                            _store_baseline(
                                self.root, self.save_baseline, _payload
                            )
                        except ValueError as exc:
                            self.refused = [str(exc)]
            if self.defect:
                self.result = Found(
                    lines=self.lines + self.defect + ["Nothing was written."],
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
                    lines=self.lines + self.refused + ["Nothing was written."],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "baseline-raise-refused",
                        "baseline": self.save_baseline,
                    },
                )
                return True
            # The written baseline's own count of size entries,
            # as in file-cap (issue #924).
            self.written_sizes, self._w_comps, self._w_problem = _load_size_baseline(
                self.root, self.save_baseline
            )
            self.written = len(self.written_sizes or {})
            if self._w_problem:
                # The read-back is the save's verification,
                # as in file-cap (issue #2550): a written
                # baseline that cannot be read back does
                # not stand as recorded, and a save that
                # reported PASS over it would report
                # success without record.
                self.result = Found(
                    lines=self.lines + [
                        f"docs-size: the size baseline this "
                        f"save wrote could not be read back: "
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
                    f"doc(s) to {self.save_baseline} from the "
                    "merged tree's measurements, judged against the "
                    "two landings' recorded claims, and verified "
                    "idempotent before writing"
                    + (
                        f"; {len(self.component_totals)} component "
                        "total(s) banked with them"
                        if self.component_totals
                        else ""
                    )
                )
                self.result = Found(
                    lines=self.lines,
                    status="PASS",
                    fields={
                        **self.fields,
                        "baseline": self.save_baseline,
                        "baselined": self.written,
                        "landing_with": self.landing_with,
                    },
                )
                return True
            if self.scoped_save:
                if baselinerecords.records_stand(
                    self.root, self.save_baseline
                ):
                    self.lines.append(
                        f"baseline: claimed {self.written} standing "
                        f"doc(s) for {self.save_baseline} — "
                        "derived against the union of the claims "
                        "standing in this change; the claims stand "
                        "unchained and chain at the landing"
                        + (
                            f"; {len(self.component_totals)} component "
                            "total(s) claimed with them"
                            if self.component_totals
                            else ""
                        )
                    )
                else:
                    self.lines.append(
                        f"baseline: derived against the claims "
                        f"standing in this change — wrote "
                        f"{self.written} standing doc(s) to "
                        f"{self.save_baseline} from the tree's "
                        "measurements, judged against the union of "
                        "the change's recorded claims, and verified "
                        "idempotent before writing"
                        + (
                            f"; {len(self.component_totals)} component "
                            "total(s) banked with them"
                            if self.component_totals
                            else ""
                        )
                    )
                self.result = Found(
                    lines=self.lines,
                    status="PASS",
                    fields={
                        **self.fields,
                        "baseline": self.save_baseline,
                        "baselined": self.written,
                        "save_form": "scoped",
                    },
                )
                return True
            if baselinerecords.records_stand(self.root, self.save_baseline):
                self.lines.append(
                    f"baseline: claimed {self.written} standing "
                    f"doc(s) for {self.save_baseline} — the claims "
                    "stand unchained and chain at the landing; "
                    "no baseline file was written"
                    + (
                        f"; {len(self.component_totals)} component "
                        "total(s) claimed with them"
                        if self.component_totals
                        else ""
                    )
                )
            else:
                self.lines.append(
                    f"baseline: wrote {self.written} standing "
                    f"doc(s) to {self.save_baseline}"
                    + (
                        f"; {len(self.component_totals)} component total(s) "
                        "banked with them"
                        if self.component_totals
                        else ""
                    )
                )
            self.result = Found(
                lines=self.lines,
                status="PASS",
                fields={**self.fields, "baseline": self.save_baseline, "baselined": self.written},
            )
            return True
        self.baseline_rel = DOCS_BASELINE if self.baseline is None else self.baseline
        if self.baseline_base is not None and not self.baseline_rel:
            self.result = Found(
                lines=[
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
        self.recorded = None
        self.recorded_components = None
        self.change_claim_problems: list[str] = []
        return False
