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


class _FileCapRunStage2:
    def _stage2(self) -> bool:
        self.band_rows.sort(key=lambda row: (-row[0], row[1]))
        self.lines += [
            f"OVER\t{size}\t{rel} ({name}, cap {cap} bytes)"
            for size, rel, name, cap in self.over_rows
        ]
        self.lines += [
            f"BAND\t{size}\t{rel} ({name}, cap {cap} bytes)"
            for size, rel, name, cap in self.band_rows
        ]
        self.lines += [
            f"DUPE\t{base}\t" + " | ".join(paths) + f" ({name})"
            for base, name, paths in self.dupe_rows
        ]
        self.header = (
            f"file-cap: {self.checked} file(s) of {len(self.types)} type(s) "
            + (
                " carried by the repository"
                if repo_files(self.root) is not None
                else f" under {', '.join(self.roots)}"
            )
        )
        if not (self.over_rows or self.dupe_rows):
            self.lines.append("no oversize files, no duplicate basenames")
        self.fields = {
            "checked": self.checked,
            "types": len(self.types),
            "over": len(self.over_rows),
            "band": len(self.band_rows),
            "dupes": len(self.dupe_rows),
            "roots": ",".join(self.roots),
        }
        self.over_map = {rel: size for size, rel, _name, _cap in self.over_rows}
        self.dupe_map: dict[str, list[str]] = {}
        for self.base, self._name, self.paths in self.dupe_rows:
            self.dupe_map[self.base] = sorted(set(self.dupe_map.get(self.base, [])) | set(self.paths))
        self.sliced = self.type_name is not None or self.limit is not None
        # The component tier's totals (issue #748): each declared
        # component's files summed whole, from the same walk the
        # caps judged — a file in several components counts toward
        # each, as components are independent totals. A sliced run
        # totals nothing: its walk covers a slice of the types, so
        # its totals would state a part as if it were the
        # subsystem.
        self.component_totals: dict[str, int] = {}
        self.component_members: dict[str, list[str]] = {}
        if self.components and not self.sliced:
            for self.component in self.components:
                self.matched = [
                    (rel, size)
                    for rel, size in self.sized.items()
                    if any(
                        fnmatch.fnmatchcase(rel, pattern)
                        for pattern in self.component.patterns
                    )
                ]
                self.component_totals[self.component.name] = sum(
                    size for _rel_path, size in self.matched
                )
                self.component_members[self.component.name] = [
                    rel for rel, _size in self.matched
                ]
                self.lines.append(
                    f"COMPONENT\t{self.component_totals[self.component.name]}\t"
                    f"{self.component.name} ({len(self.matched)} file(s))"
                )
            self.fields["components"] = len(self.component_totals)
        if self.change_base is not None:
            if self.save_baseline:
                self.result = Found(
                    lines=[self.header] + self.lines + [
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
                    lines=[self.header] + self.lines + [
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
                    lines=[self.header] + self.lines + [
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
            if self.sliced:
                self.result = Found(
                    lines=[self.header] + self.lines + [
                        "--change-base judges the whole standing "
                        "baseline at the base ref, and a "
                        "--type/--limit run judges a slice of the "
                        "tree — the two do not join. Re-run without "
                        "--type/--limit. Nothing was judged."
                    ],
                    status="FAIL",
                    fields={
                        **self.fields,
                        "error": "change-base-with-slice",
                        "change_base": self.change_base,
                    },
                )
                return True
        return False
