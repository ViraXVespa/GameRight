from __future__ import annotations
import fnmatch
from pathlib import Path
from gameright.core.found import Found, _missing_root, _rel
from gameright.core.doclayout import canonical_rel, doc_dir, under
from ..trackedfiles import repo_files


# The demo's docs-size default: docs at or over 8 KB are listed OVER.
DOCS_SIZE_BYTES = 8_000


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default and its limit and
# tier/component keys, stated here — in the check's own
# module — and composed into DEFAULT_PROVE_RULES by the
# ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {
    "classes": (),
    "limit": DOCS_SIZE_BYTES,
    "tiers": (),
    "components": (),
}


# Doc folders whose size is not the sweep's business (demo: SIZE_SKIP).
DOC_SKIP_PREFIXES = (
    "design/changelog/",
    "design/code-map-rows.d/",
    "design/refs/",
    "design/tasks/",
    "state/benchmarks/fixtures/",
    "state/benchmarks/subjects/",
    "state/benchmarks/work/",
)


def _doc_files(root: Path) -> list[Path]:
    """The docs the sweep judges: the root's Markdown files and
    every Markdown file under the four documentation folders the
    layout resolver places (design, protocol, state, docs) and
    under .grok/skills. Only files the repository carries count,
    and the exempt files (the changelog and generated files,
    ROADMAP.md among them) are left out (issue #1942)."""
    bases = ["design", "protocol", "state", "docs"]
    folders = [doc_dir(root, kind) for kind in bases]
    out: list[Path] = list(root.glob("*.md"))
    for folder in folders + [root / ".grok/skills"]:
        if folder.is_dir():
            out += list(folder.rglob("*.md"))
    carried = repo_files(root)
    result = []
    for path in set(out):
        if not path.is_file():
            continue
        rel = _rel(root, path)
        if carried is not None and rel not in carried:
            continue
        if under(root, rel, *DOC_SKIP_PREFIXES) or _doc_exempt(root, rel):
            continue
        result.append(path)
    return sorted(result)


def _doc_exempt(root: Path, rel: str) -> bool:
    """Whether rel is a changelog or generated file, which no
    docs budget judges."""
    canon = canonical_rel(root, rel)
    name = canon.rsplit("/", 1)[-1]
    return (
        name == "CHANGELOG.md"
        or canon == "ROADMAP.md"
        or canon.startswith("generated/")
        or canon.startswith("changelog/")
    )


def _doc_tier(tiers: tuple, rel: str, root: Path | None = None) -> tuple[str, int] | None:
    """The (name, limit) of the first declared tier whose path
    patterns match rel, or None when no tier claims the doc.

    First declared match wins: the declaration order is the
    semantics, so a specific tier named before a broad one
    judges the docs they share."""
    canon = canonical_rel(root, rel) if root is not None else rel
    for name, tier_limit, patterns in tiers:
        if any(
            fnmatch.fnmatchcase(rel, pattern) or fnmatch.fnmatchcase(canon, pattern)
            for pattern in patterns
        ):
            return name, tier_limit
    return None


def docs_size(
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
) -> Found:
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

    Without `landing_with`, a save from a change's own tree
    is scoped, as in file-cap (issue #2841): judged against
    the union of the claims standing in that change, minting
    only what the union does not cover; the whole-tree save
    stands only on the baselines report's save route, the
    weekly consolidation act's chartered invocation.

    With `change_base` naming a git ref, the judgement is a
    change judgement instead (issue #873): the change is
    judged against the baseline as it stands at that ref —
    the base's baselines — with the working file read only
    as claims (an upward claim applies where its raise
    records chain from the base value to the claimed value).
    The movement against that anchor — new, grown and
    stale alike — is measurement, never the head's failure
    (issue #2841, GR #2675's design): the movement lines are
    the weekly consolidation act's working list, claims are
    that act's to write, and the chain's verdict is a
    landing-act signal on main. The one failure the form
    carries is the claims' form — the problems in the
    records the change itself carries. The change form
    joins no save, no --baseline-base and no disabled
    baseline, and the flat sweep carries no baseline for it
    to anchor on."""
    from ..docssizerun import _DocsSizeRun
    return _DocsSizeRun(root, limit=limit, tiers=tiers, components=components, list_all=list_all, baseline=baseline, save_baseline=save_baseline, allow_raise=allow_raise, baseline_base=baseline_base, landing_with=landing_with, change_base=change_base, whole_tree_save=whole_tree_save).execute()


# The demo's --dupes minimum: a normalized sentence shorter than
# this is a fragment or a connective phrase, not a rule standing
# in two homes.
DOC_DUPES_MIN_CHARS = 60
