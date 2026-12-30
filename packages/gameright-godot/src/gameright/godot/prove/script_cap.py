from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from gameright.prove.baselines import _baseline_fields, _baseline_lines, _baseline_split, _change_baseline_lines, _change_dupe_baseline_lines, _dupe_baseline_fields, _dupe_baseline_lines, _dupe_split
from .files import SCRIPT_CAP_BYTES
from .measure import _script_cap_measure
from .capbase import _script_cap_change_base
from .save import _script_cap_save
from .recorded import _script_cap_recorded
# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ()}


def script_cap(
    root: Path,
    *,
    limit: int = SCRIPT_CAP_BYTES,
    baseline: str | None = None,
    save_baseline: str | None = None,
    allow_raise: tuple[str, str] | None = None,
    baseline_base: str | None = None,
    landing_with: str | None = None,
    change_base: str | None = None,
    whole_tree_save: bool = False,
) -> Found:
    """Duplicate .gd basenames, stray .gd files, oversize scripts.

    The cap and the dupe scan cover the project's own scripts. Files
    under addons/ are vendored plugins: a legitimate home (never a
    stray), but not the project's code to cap or rename — the demo's
    own cap draws the same line (its live set is scripts/ + tools/).

    Under the cap sits the sweep band (issue #278, the demo's
    second tier): a script at or over half the cap and under it is
    reported as a BAND row — working pressure for a size sweep,
    never a failure, so the verdict and the OVER / DUPE / STRAY
    rows stand exactly as they did without the band. script-cap
    has no per-type declaration layer, so its band floor simply
    derives from the cap in force (half of it, the demo's 5,000
    under the 10,000 floor); a ``limit`` override moves it too.

    The verdict ratchets against a cap baseline (issue #338),
    file-cap's discipline carried to this check: `baseline`
    names the file — None reads the conventional
    design/script-cap-baseline.json when it stands, "" disables
    the ratchet — and `save_baseline` writes the current
    oversize and dupe maps to the named file instead of judging
    against one. The baseline records the oversize scripts with
    their sizes and each duplicate basename with the paths it
    stands at; recorded debt stands at exactly its recorded
    shape, new or grown debt fails, and a recorded entry that
    shrank, changed, or resolved is stale until the baseline is
    re-saved. Strays are never baselined: a stray is a placement
    error, not standing debt, and fails under any baseline. A
    ``limit`` override judges under a different cap than the
    baseline records, so it never consults or writes one — and
    says so when a baseline file stands.

    A re-save is refused when it would raise an entry or add
    one the baseline never recorded (issue #472), unless
    `allow_raise` carries the deliberate raise's (reason,
    issue), which is then recorded on each raised entry. And
    `baseline_base` names a git ref the standing baseline is
    also judged against — the base check of the same issue:
    upward moves since the ref must be covered by the raise
    records standing on the entries.

    With `landing_with` naming the incoming ref of a merge,
    the save is a landing derivation instead (issue #661),
    file-cap's shape carried to this check through the shared
    cap writer: the baseline is recomputed from this tree's
    measurements judged against the union of the two
    landings' recorded claims, so a sibling landing that
    moved the same baseline is an ordinary event, not a
    conflict to resolve by hand.

    Without `landing_with`, a save from a change's own tree
    is scoped, as in file-cap (issue #2841): judged against
    the union of the claims standing in that change, minting
    only what the union does not cover; the whole-tree save
    stands only on the baselines report's save route, the
    weekly consolidation act's chartered invocation.

    With `change_base` naming a git ref, the judgement is a
    change judgement (issue #873): judged against the baseline
    at that ref, the working file read only as claims. The
    movement — new, grown and stale alike — is measurement,
    the weekly consolidation act's working list, never the
    head's failure (issue #2841, GR #2675's design); the one
    failure the form carries beside strays is the claims'
    form, the problems in the records the change itself
    carries. Strays fail as they always have. The change form
    joins no save, no --baseline-base, no disabled baseline
    and no --limit.
    """
    measured_out = _script_cap_measure(root, limit)
    if isinstance(measured_out, Found):
        return measured_out
    (dupe_map, dupes, fields, lines, measured, over, over_map, own, problem, sliced,
     stray) = measured_out
    refused = _script_cap_change_base(
        baseline, baseline_base, change_base, fields, lines, save_baseline, sliced
    )
    if refused is not None:
        return refused
    saved = _script_cap_save(
        allow_raise, dupe_map, fields, landing_with, lines, measured, over_map,
        problem, root, save_baseline, stray, whole_tree_save=whole_tree_save
    )
    if isinstance(saved, Found):
        return saved
    problem = saved
    loaded = _script_cap_recorded(
        baseline, baseline_base, change_base, dupes, fields, lines, over, own,
        problem, root, sliced, stray
    )
    if isinstance(loaded, Found):
        return loaded
    (base_problems, baseline_rel, change_claim_problems, fields, lines,
     recorded, recorded_dupes) = loaded
    standing, new, grown, stale = _baseline_split(over_map, recorded, measured)
    if change_base is not None:
        lines += _change_baseline_lines(
            "script-cap", baseline_rel, change_base, recorded,
            standing, new, grown, stale, measured,
        )
    else:
        lines += _baseline_lines(
            "script-cap", baseline_rel, recorded, standing, new, grown, stale,
            measured,
        )
    d_standing, d_new, d_grown, d_stale = _dupe_split(dupe_map, recorded_dupes)
    if recorded_dupes or dupe_map:
        if change_base is not None:
            lines += _change_dupe_baseline_lines(
                "script-cap",
                baseline_rel,
                change_base,
                recorded_dupes,
                d_standing,
                d_new,
                d_grown,
                d_stale,
                dupe_map,
            )
        else:
            lines += _dupe_baseline_lines(
                "script-cap",
                baseline_rel,
                recorded_dupes,
                d_standing,
                d_new,
                d_grown,
                d_stale,
                dupe_map,
            )
    lines += base_problems
    lines += change_claim_problems
    # In the change form the movement is measurement, never
    # the head's failure (issue #2841, GR #2675's design):
    # new, grown and stale alike stand in the lines above as
    # the weekly consolidation act's working list, and the
    # one failure the form carries beside strays is the
    # claims' form — the problems in the records the change
    # itself carries. Strays are not baseline debt in any
    # form and fail as they always have. The chain's verdict
    # stands in the bare form, a landing-act signal on main.
    # (Stale was already untaxed here, issue #873; the cure
    # carries the same standing to the whole movement.)
    if change_base is not None:
        problems = len(stray) + len(change_claim_problems)
    else:
        problems = (
            len(new) + len(grown)
            + len(d_new) + len(d_grown)
            + len(stale) + len(d_stale)
            + len(stray)
            + len(base_problems)
            + len(change_claim_problems)
        )
    fields = _baseline_fields(fields, baseline_rel, standing, new, grown, stale)
    fields = _dupe_baseline_fields(fields, d_standing, d_new, d_grown, d_stale)
    if base_problems:
        fields["baseline_base_problems"] = len(base_problems)
    if change_base is not None:
        fields["change_base"] = change_base
        if change_claim_problems:
            fields["change_claim_problems"] = len(change_claim_problems)
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields=fields,
    )
