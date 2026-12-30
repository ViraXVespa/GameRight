"""file-cap — per-type size cap and duplicate basenames.

Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.
"""
from __future__ import annotations

import fnmatch
from pathlib import Path

from gameright.core.found import (
    FILE_CAP_BYTES,
    Found,
    _missing_root,
    _rel,
    _walk,
    band_floor,
    code_roots,
    file_components,
    file_types,
)

# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ()}


from .trackedfiles import repo_files
from .baselines import (
    FILE_CAP_BASELINE,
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
    _raise_refusal_remedy,
    _landing_cap_payload,
    _store_baseline,
    _write_cap_baseline,
    _write_cap_baseline_at_landing,
    baseline_base_problems,
    change_baseline,
    change_claims,
    landing_claims,
)


# --------------------------------------------------------------------------
# file-cap — per-type size cap and duplicate basenames (issue #101)
# --------------------------------------------------------------------------


def _typed_files(root: Path, roots: list[str], exts: tuple[str, ...]) -> list[Path]:
    """Files of one type under the tree's code roots, sorted.

    The universe is the code roots, full stop (issue #1989):
    where git can list the tree, the carried files inside the
    roots stand as the enumeration — an ignored file such as a
    build copy never counts (issue #1942) — and a carried file
    outside the roots is not this check's to judge. Where git
    cannot list the tree, the walk over the code roots stands
    as before."""
    carried = repo_files(root)
    if carried is not None:
        prefixes = tuple(rel_root.strip("/") + "/" for rel_root in roots)
        return sorted(
            root / rel
            for rel in carried
            if rel.lower().endswith(exts)
            and rel.startswith(prefixes)
            and (root / rel).is_file()
        )
    out: list[Path] = []
    for rel_root in roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for dirpath, filenames in _walk(base):
            for name in filenames:
                if name.lower().endswith(exts):
                    out.append(dirpath / name)
    return sorted(out)


def file_cap(
    root: Path,
    *,
    type_name: str | None = None,
    limit: int | None = None,
    baseline: str | None = None,
    save_baseline: str | None = None,
    allow_raise: tuple[str, str] | None = None,
    baseline_base: str | None = None,
    landing_with: str | None = None,
    change_base: str | None = None,
    whole_tree_save: bool = False,
) -> Found:
    """Size cap and duplicate basenames, per configured file type.

    The generic surface the Godot script-cap never tried to be
    (issue #101): the tree declares its file types — name,
    extensions, an independent byte limit per type — as a
    ``file_types`` section in design/routes.yaml, and this check
    caps every file of each type under the tree's code roots and
    fails on duplicate basenames within a type. Undeclared, the
    types are the defaults (python + gdscript at 10,000 bytes).
    The Godot stray-file rule does not carry over: the universe
    is the code roots, full stop — where a project's code lives
    is its own layout, not a Godot assumption.

    The dupe rule counts in the type's declared scope (issue
    #165): ``roots`` across the whole code-root set, ``package``
    within one directory only, ``off`` not at all, with
    ``dupe_allow`` naming basenames the rule allows anyway.
    Undeclared, the scope follows the type's extensions —
    gdscript ``roots`` (class_name registration is project-wide),
    python ``package`` (modules resolve by dotted path, so a
    basename in another package is a different module, and an
    ``__init__.py`` — one per directory by construction — is
    never a dupe). A Godot tree's verdicts are unchanged unless
    its declaration opts into another scope.

    Under the cap sits the sweep band (issue #278, the demo's
    second tier): a file at or over its type's band floor and
    under the cap is reported as a BAND row — working pressure
    for a size sweep, never a failure, so the verdict, the OVER
    and DUPE rows, and the exit code stand exactly as they did
    without the band. The band floor is the type's declared
    ``band`` or, undeclared, half its limit (the demo's 5,000
    under a 10,000 floor); a ``limit`` override moves a derived
    band with it. Consumers read the band from these rows —
    bot-status's size-sweep headline is one — rather than
    re-walking the tree to recompute it.

    ``limit`` overrides the cap of the single type named by
    ``type_name``; without a type it has no honest meaning (each
    type carries its own limit), so it is refused in plain words.
    A run whose selected types hold no files at all examined
    nothing, and says so as an INFO — never a vacuous PASS
    (issue #64's rule).

    The verdict ratchets against a size baseline (issue #283;
    see the baseline section above): `baseline` names the
    file — None reads the conventional
    design/file-cap-baseline.json when it stands, "" disables
    the ratchet — and `save_baseline` writes the current
    over-cap map to the named file instead of judging against
    one. A recorded entry is judged against its file's
    measured size wherever the file stands against the cap
    (issue #924): growth on a recorded entry inside the band
    is growth on baselined debt, and a save banks it under
    the raise pair instead of writing the entry away. The baseline covers the dupe debt too (issue #338):
    it records each duplicate basename with the paths it
    stands at, and a recorded dupe stands at exactly its
    recorded paths — more paths is new debt, fewer or changed
    paths or a resolved dupe is stale until the baseline is
    re-saved. With no baseline standing, duplicate basenames
    fail as they always have. A sliced run (a ``type_name``
    or ``limit`` override) never consults or writes one — the
    baseline records the whole standing debt under the
    declared caps, not a slice of it — and says so when a
    baseline file stands.

    A re-save is refused when it would raise an entry or add
    one the baseline never recorded (issue #472), unless
    `allow_raise` carries the deliberate raise's (reason,
    issue), which is then recorded on each raised entry. The
    refusal's RESULT fields name the remedy — the two flags,
    or the record shape a malformed allowance must take — so
    the surface an agent reads at the point of failure is
    self-sufficient (issue #561). And
    `baseline_base` names a git ref the standing baseline is
    also judged against — the base check of the same issue:
    upward moves since the ref must be covered by the raise
    records standing on the entries.

    The component tier (issue #748) rides the same ratchet:
    a tree may declare components — named subsystems, each a
    package or directory set — as a ``file_components``
    section in design/routes.yaml, and the check totals the
    bytes of each component's cap-checked files, printed as
    COMPONENT rows. With a baseline standing, each total is
    banked in the same file as a component record and judged
    by the same standing / new / grown / stale split, so a
    subsystem's growth is judged as a whole while every file
    stays under its own cap. A component carries no declared
    limit and there is no tree cap: the banked total is the
    budget, and raising it takes the same deliberate raise
    as any entry. A sliced run totals nothing — the baseline
    records the whole tree's totals, not a slice's.

    With `landing_with` naming the incoming ref of a merge,
    the save is a landing derivation instead (issue #661):
    the baseline is recomputed from this tree's measurements
    judged against the union of the two landings' recorded
    claims — the baseline's versions at the merge base, at
    HEAD, and at the incoming ref, the dupe half against the
    union of the recorded paths — so a sibling landing that
    moved the same baseline is an ordinary event, not a
    conflict to resolve by hand. Growth beyond every claim
    is refused under the same never-up discipline.

    Without `landing_with`, a save from a change's own tree
    is scoped (issue #2841): it judges against the union of
    the claims standing in that change — the baseline's
    versions at the merge base with the tree's declared
    change-base, at HEAD with the working copy folded in,
    and at that ref as it now stands — and mints only what
    the union does not cover, written as the change's own
    claims. The whole-tree save, which mints a record for
    every grown entry in the tree under the running pair,
    stands only on the baselines report's save route (the
    weekly consolidation act's chartered invocation); where
    no claim stands anywhere the save is an introduction
    and the plain writer judges it.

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
    joins no save, no --baseline-base, no disabled baseline
    and no slice."""
    from .filecaprun import _FileCapRun
    return _FileCapRun(root, type_name=type_name, limit=limit, baseline=baseline, save_baseline=save_baseline, allow_raise=allow_raise, baseline_base=baseline_base, landing_with=landing_with, change_base=change_base, whole_tree_save=whole_tree_save).execute()
