from __future__ import annotations
from pathlib import Path
from .. import baselinerecords
from .records import _baseline_records_at_ref
from .claimedmap import _claimed_size_map, _merge_base_ref
from .claim import _dupe_claim_problems
from .componentcovered import _component_rise_covered
from .baseline import _prior_baseline_entries
from .baselinecap import _recorded_paths
from .baselineform import _recorded_size


def change_baseline(
    root: Path,
    rel: str,
    ref: str,
    *,
    dupes: bool,
    components: bool = True,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
) -> tuple[
    str,
    dict[str, int] | None,
    dict[str, list[str]] | None,
    dict[str, int] | None,
    list[str],
    str,
]:
    """(state, sizes, dupe paths, component totals, problems,
    problem) — the effective baseline a change is judged
    against under --change-base (see the section header).
    dupes selects the cap grammar and the dupe claims;
    components=False leaves the component tier's claims
    unjudged and its totals standing as read (script-cap's
    form: it carries totals it does not judge).

    state is "anchored" (a baseline stands at the ref; the
    maps are its values raised by the change's valid claims),
    "introduced" (none stands at the ref and the change's own
    file stands: the maps are the file's own values, the
    introduction judged as its own record), or "absent" (no
    baseline stands at the ref or in the tree: the maps are
    None and the ratchet does not engage, exactly as a tree
    with no baseline judges today). problems are the claim
    problems (an upward claim its records do not cover; a
    baseline deleted under a standing base) — the judgement
    fails on them alone: in the change form the movement is
    measurement, never the head's failure (issue #2841).
    problem
    is the hard failure: the ref cannot be read, or the
    baseline standing at it cannot be parsed — the caller
    refuses the run on it, in its words.

    measured and component_members carry the component
    tier's coverage evidence (issue #2026): the owning
    check's measured sizes for every file it walked, and
    the members it names for each component. Standing
    together, an upward component claim the standing
    claims' own records cover — the versions this judgement
    already reads: the ref's, the merge base's, the
    change's own — is excused the pair, under the landing
    derivation's rule (_component_rise_covered, #1286).
    Unmeasured or memberless, no claim is excused:
    coverage is a claim the judgement states only on
    evidence, as in the derivation."""
    base, problem = _baseline_records_at_ref(root, rel, ref, dupes=dupes)
    if problem:
        return "", None, None, None, [], problem
    # The scoping anchor (issue #1243): the baseline's records
    # at the merge base of HEAD and the ref, read where a merge
    # base can be read at all. An anchor that cannot be read
    # (no merge base, an unparseable baseline standing there)
    # leaves the claim judgement in its strict form — the
    # scoping engages only on a read anchor, never on a guess.
    anchor_sizes: dict[str, dict] | None = None
    anchor_dupes: dict[str, dict] | None = None
    anchor_components: dict[str, dict] | None = None
    if base is not None:
        merge_base = _merge_base_ref(root, ref)
        if merge_base is not None:
            anchor, anchor_problem = _baseline_records_at_ref(
                root, rel, merge_base, dupes=dupes
            )
            if not anchor_problem:
                if anchor is None:
                    anchor_sizes, anchor_dupes, anchor_components = (
                        {},
                        {},
                        {},
                    )
                else:
                    anchor_sizes, anchor_dupes, anchor_components = anchor
    claim_sizes, claim_dupes, claim_components = _prior_baseline_entries(
        root, rel
    )
    working_stands = (root / rel).is_file() or baselinerecords.records_stand(
        root, rel
    )
    if base is None:
        if not working_stands:
            return "absent", None, None, None, [], ""
        sizes: dict[str, int] = {}
        for name, record in claim_sizes.items():
            size = _recorded_size(record)
            if size is not None:
                sizes[name] = size
        dupe_map: dict[str, list[str]] = {}
        if dupes:
            for name, record in claim_dupes.items():
                paths = _recorded_paths(record)
                if paths is not None:
                    dupe_map[name] = paths
        components: dict[str, int] = {}
        for name, record in claim_components.items():
            size = _recorded_size(record)
            if size is not None:
                components[name] = size
        return "introduced", sizes, dupe_map, components, [], ""
    base_sizes, base_dupes, base_components = base
    base_size_map: dict[str, int] = {}
    for name, record in base_sizes.items():
        size = _recorded_size(record)
        if size is not None:
            base_size_map[name] = size
    base_dupe_map: dict[str, list[str]] = {}
    for name, record in base_dupes.items():
        paths = _recorded_paths(record)
        if paths is not None:
            base_dupe_map[name] = paths
    base_component_map: dict[str, int] = {}
    for name, record in base_components.items():
        size = _recorded_size(record)
        if size is not None:
            base_component_map[name] = size
    if not working_stands:
        return (
            "anchored",
            base_size_map,
            base_dupe_map,
            base_component_map,
            [
                f"{rel} stood at {ref} and is gone in this "
                "change — deleting a baseline disarms its cap; "
                "the baseline is re-derived at landing, never "
                "deleted by a change"
            ],
            "",
        )
    sizes, problems = _claimed_size_map(
        rel, ref, base_sizes, claim_sizes, anchor_sizes
    )
    if components:
        component_coverage = None
        if measured is not None and component_members is not None:
            # The claims the coverage rule reads, in the
            # landing derivation's order (base / ours /
            # theirs): the merge base's version where one
            # was read, the change's own, the ref's.
            coverage_claims: list[
                tuple[dict[str, dict], dict[str, dict], dict[str, dict]]
            ] = []
            if anchor_sizes is not None:
                coverage_claims.append(
                    (anchor_sizes, anchor_dupes or {}, anchor_components or {})
                )
            coverage_claims.append((claim_sizes, claim_dupes, claim_components))
            coverage_claims.append((base_sizes, base_dupes, base_components))

            def component_coverage(
                name: str, base_size: int | None, claim_size: int
            ) -> bool:
                if base_size is None:
                    return False
                return _component_rise_covered(
                    coverage_claims,
                    name,
                    base_size,
                    claim_size,
                    measured,
                    component_members.get(name),
                )

        component_map, component_problems = _claimed_size_map(
            rel,
            ref,
            base_components,
            claim_components,
            anchor_components,
            rise_covered=component_coverage,
        )
        problems += component_problems
    else:
        # The caller judges no component tier (script-cap):
        # the base's totals stand as read, and claims on them
        # are not this judgement's to cover or refuse.
        component_map = base_component_map
    dupe_map = dict(base_dupe_map)
    if dupes:
        for name in sorted(claim_dupes):
            cur_paths = _recorded_paths(claim_dupes[name])
            if cur_paths is None:
                continue
            base_paths = base_dupe_map.get(name)
            if base_paths is not None and not (
                set(cur_paths) - set(base_paths)
            ):
                continue
            claim_problems = _dupe_claim_problems(
                rel,
                ref,
                name,
                base_paths,
                cur_paths,
                base_dupes.get(name) or {},
                claim_dupes[name],
                (anchor_dupes or {}).get(name)
                if anchor_dupes is not None
                else None,
            )
            if claim_problems:
                problems += claim_problems
            else:
                dupe_map[name] = cur_paths
    return "anchored", sizes, dupe_map, component_map, problems, ""
