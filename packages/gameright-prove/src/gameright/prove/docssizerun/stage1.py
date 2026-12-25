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


class _DocsSizeRunStage1:
    def _stage1(self) -> bool:
        if self.limit < 0:
            self.result = Found(
                lines=[
                    f"--limit must be 0 or more, got {self.limit}: a negative "
                    "limit names no byte size — every doc is at or over "
                    "it, so the sweep would report the whole tree as "
                    "over. Nothing was swept."
                ],
                status="FAIL",
                fields={"error": "negative-limit", "limit": self.limit},
            )
            return True
        for self.name, self.tier_limit, self._patterns in self.tiers:
            if self.tier_limit < 0:
                self.result = Found(
                    lines=[
                        f"tier {self.name!r} declares a limit of {self.tier_limit}: "
                        "a negative limit names no byte size — every doc "
                        "in the tier is at or over it, so the budget "
                        "would report the whole tier as over. Nothing "
                        "was swept."
                    ],
                    status="FAIL",
                    fields={
                        "error": "negative-tier-limit",
                        "tier": self.name,
                        "limit": self.tier_limit,
                    },
                )
                return True
        if not self.root.is_dir():
            self.result = _missing_root(self.root, "docs to size")
            return True
        self.files = _doc_files(self.root)
        if not self.files:
            self.result = Found(
                lines=[
                    f"No Markdown docs under {self.root} (root, design/, docs/, .grok/skills/).",
                    "Docs-size sweeps a documented tree; this one has no docs to size.",
                ],
                fields={"files": 0, "over": 0},
            )
            return True
        self.rows = sorted(
            ((path.stat().st_size, _rel(self.root, path)) for path in self.files),
            key=lambda row: (-row[0], row[1]),
        )
        if not self.tiers:
            if self.change_base is not None:
                self.result = Found(
                    lines=[
                        "--change-base judges a change against the "
                        "base's size baseline, and the flat sweep "
                        "carries no baseline — the ratchet stands "
                        "only under the prove ruleset's tiers. "
                        "Declare tiers, or drop --change-base. "
                        "Nothing was judged."
                    ],
                    status="FAIL",
                    fields={
                        "error": "change-base-without-tiers",
                        "change_base": self.change_base,
                        "files": len(self.files),
                    },
                )
                return True
            self.over_rows = [row for row in self.rows if row[0] >= self.limit]
            self.lines = [f"docs-size: {len(self.files)} docs, {len(self.over_rows)} at or over {self.limit} bytes"]
            for self.size, self.rel in self.rows if self.list_all else self.over_rows:
                self.lines.append(f"{'OVER ' if self.size >= self.limit else ''}{self.rel} bytes={self.size}")
            if not self.over_rows and not self.list_all:
                self.lines.append("no docs at or over the limit")
            self.result = Found(
                lines=self.lines,
                status="INFO",
                fields={"files": len(self.files), "over": len(self.over_rows), "limit": self.limit},
            )
            return True
        self.judged = []
        for self.size, self.rel in self.rows:
            self.match = _doc_tier(self.tiers, self.rel, self.root)
            self.tier_name, self.budget = self.match if self.match is not None else ("default", self.limit)
            self.judged.append((self.size, self.rel, self.tier_name, self.budget))
        self.over_rows = [row for row in self.judged if row[0] >= row[3]]
        self.over_by_tier: dict[str, int] = {}
        for self._size, self._rel_path, self.tier_name, self._budget in self.over_rows:
            self.over_by_tier[self.tier_name] = self.over_by_tier.get(self.tier_name, 0) + 1
        self.tier_desc = ", ".join(
            f"{name} {tier_limit}" for name, tier_limit, _patterns in self.tiers
        )
        self.lines = [
            f"docs-size: {len(self.files)} docs, {len(self.over_rows)} over budget "
            f"(tiers: {self.tier_desc}; default {self.limit})"
        ]
        self.shown = self.judged if self.list_all else self.over_rows
        for self.size, self.rel, self.tier_name, self.budget in self.shown:
            self.lines.append(
                f"{'OVER ' if self.size >= self.budget else ''}{self.rel} bytes={self.size} "
                f"(tier {self.tier_name}, budget {self.budget})"
            )
        if not self.over_rows and not self.list_all:
            self.lines.append("no docs over budget")
        self.fields = {
            "files": len(self.files),
            "over": len(self.over_rows),
            "limit": self.limit,
            "tiers": [name for name, _tier_limit, _patterns in self.tiers],
            "over_by_tier": self.over_by_tier,
        }
        # The component tier's totals (issue #748): each declared
        # component's docs summed whole, from the same rows the
        # tiers judged — a doc in several components counts toward
        # each, as components are independent totals.
        self.component_totals: dict[str, int] = {}
        self.component_members: dict[str, list[str]] = {}
        for self.name, self.patterns in self.components:
            self.matched = [
                (size, rel)
                for size, rel in self.rows
                if any(fnmatch.fnmatchcase(rel, pattern) for pattern in self.patterns)
            ]
            self.component_totals[self.name] = sum(size for size, _rel_path in self.matched)
            self.component_members[self.name] = [rel for _size, rel in self.matched]
            self.lines.append(
                f"COMPONENT\t{self.component_totals[self.name]}\t{self.name} "
                f"({len(self.matched)} doc(s))"
            )
        if self.components:
            self.fields["components"] = len(self.component_totals)
        self.over_map = {rel: size for size, rel, _tier_name, _budget in self.over_rows}
        self.measured = {rel: size for size, rel in self.rows}
        return False
