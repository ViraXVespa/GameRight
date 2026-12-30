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
from .stage1 import _DocsSizeRunStage1
from .stage2 import _DocsSizeRunStage2
from .stage3 import _DocsSizeRunStage3
from .stage4 import _DocsSizeRunStage4


class _DocsSizeRun(_DocsSizeRunStage1, _DocsSizeRunStage2, _DocsSizeRunStage3, _DocsSizeRunStage4):
    """List docs at or over the size limit, largest first (a sweep).

    With tiers declared (the tree's prove ruleset, issue #279),
    the sweep becomes a budget: each doc is judged under the
    first declared tier whose path patterns match it, at that
    tier's limit, and a doc no tier claims is judged under
    `limit` — the default tier. The check then FAILs while any
    doc stands over its budget and PASSes when every doc
    stands within its own, and each listed row names the tier
    it was judged under. Undeclared, the behaviour is exactly
    the long-standing sweep: one flat limit, an INFO listing.

    In tiers mode the verdict ratchets against a size baseline
    (issue #283; see the baseline section above): `baseline`
    names the file — None reads the conventional
    design/docs-baseline.json when it stands, "" disables the
    ratchet — and `save_baseline` writes the current over-budget
    map to the named file instead of judging against one. The
    flat sweep carries no baseline: an INFO listing fails
    nothing, so there is no verdict to ratchet.

    A re-save is refused when it would raise an entry or add
    one the baseline never recorded (issue #472), unless
    `allow_raise` carries the deliberate raise's (reason,
    issue), which is then recorded on each raised entry. And
    `baseline_base` names a git ref the standing baseline is
    also judged against — the base check of the same issue:
    upward moves since the ref must be covered by the raise
    records standing on the entries.

    The component tier (issue #748) rides the same ratchet in
    tiers mode: `components` names declared subsystems — each
    a (name, path patterns) pair from the tree's prove
    ruleset, beside its tiers — and the sweep totals the
    bytes of each component's docs, printed as COMPONENT
    rows. With a baseline standing, each total is banked in
    the same file as a component record and judged by the
    same standing / new / grown / stale split, so a doc
    subsystem's growth is judged as a whole while every doc
    stays under its own tier budget. A component carries no
    declared limit: the banked total is the budget, and
    raising it takes the same deliberate raise as any entry.
    The flat sweep totals nothing — it carries no baseline,
    so there is no verdict for a total to join.

    With `landing_with` naming the incoming ref of a merge,
    the save is a landing derivation instead (issue #661):
    the baseline is recomputed from this tree's measurements
    judged against the union of the two landings' recorded
    claims — the baseline's versions at the merge base, at
    HEAD, and at the incoming ref — so a sibling landing that
    moved the same baseline is an ordinary event, not a
    conflict to resolve by hand. Growth beyond every claim
    is refused under the same never-up discipline.

    With `change_base` naming a git ref, the judgement is a
    change judgement instead (issue #873): the change is
    judged against the baseline as it stands at that ref —
    the base's baselines — with the working file read only
    as claims (an upward claim applies where its raise
    records chain from the base value to the claimed value).
    New and grown debt against that anchor fails, as the
    change's own; stale is reported and never taxed, because
    it banks at landing, where the baseline is re-derived
    from the landed tree. The change form joins no save, no
    --baseline-base and no disabled baseline, and the flat
    sweep carries no baseline for it to anchor on."""
    def __init__(self, 
        root: Path,
        *,
        limit: int = DOCS_SIZE_BYTES,
        tiers: tuple = (),
        components: tuple = (),
        list_all: bool = False,
        baseline: str | None = None,
        save_baseline: str | None = None,
        allow_raise: tuple[str, str] | None = None,
        baseline_base: str | None = None,
        landing_with: str | None = None,
        change_base: str | None = None,
        whole_tree_save: bool = False,
    ):
        self.root = root
        self.limit = limit
        self.tiers = tiers
        self.components = components
        self.list_all = list_all
        self.baseline = baseline
        self.save_baseline = save_baseline
        self.allow_raise = allow_raise
        self.baseline_base = baseline_base
        self.landing_with = landing_with
        self.change_base = change_base
        self.whole_tree_save = whole_tree_save
        self.result = None


    def execute(self):
        for stage in (self._stage1, self._stage2, self._stage3, self._stage4):
            if stage():
                return self.result
        return self.result
