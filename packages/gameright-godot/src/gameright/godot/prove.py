"""``gameright prove`` — the Godot half, in the Godot toolset.

The generic static checks (contracts, catalogs, load-graph,
docs-size, selftests, and the diff-driven prove umbrella) moved to
the gameright-prove package in step 4 (``gameright.prove.prove``).
This module is the prove group's Godot-shaped half, moved from the
root distribution's ``wdbtools`` into the Godot toolset in step 5:

    script-cap  duplicate .gd basenames, stray .gd outside the
                tree's code roots, and the per-file size cap
                (demo: script-cap)
    format / style
                thin read-only surfaces over gdtoolkit (gdformat /
                gdlint), the hygiene kit's other half, entering
                through the deps machinery as declared external
                programs of this toolset (issue #1005) — findings
                are the result, nothing is ever rewritten.
    dupes / unused / extract
                thin surfaces over the godot-qa kit, as the audit
                slated. extract is the odd one out in shape only:
                where dupes and unused sweep a whole tree, it
                judges one named extraction proposal against the
                demo's gated extract flow (measured duplication,
                the do-not-merge list, the receiving owner's
                floor) and moves nothing. The kit is folded into this same
                distribution (the ``godot_qa`` import package rides
                beside this toolset, per Vira's fold ruling), and
                this module imports it lazily, inside the builders:
                the module stays stdlib-only at import time, and an
                install without the kit importable gets a
                plain-words INFO result naming the install, never a
                crash.

The Godot-runtime gates (gd-load, import, smoke, warnscan, build)
live in gates.py, beside this module; the umbrella in
gameright-prove selects script-cap and gd-load from this package
through its lazy optional import — with the Godot toolset absent
its selections degrade to a plain-words INFO there (the generic
package stands on core alone).
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from gameright.core.deps import find_program
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    stray_ok,
)
from gameright.prove.baselines import (
    SCRIPT_CAP_BASELINE,
    _baseline_fields,
    _baseline_lines,
    _baseline_split,
    _change_baseline_lines,
    _change_dupe_baseline_lines,
    _dupe_baseline_fields,
    _dupe_baseline_lines,
    _dupe_split,
    _load_cap_baseline,
    _write_cap_baseline,
    _write_cap_baseline_at_landing,
    baseline_base_problems,
    change_baseline,
    landing_claims,
)
from gameright.prove.ruleset import gate_off, measured_not_blocking

# The demo's Bot script floor (BOT.md, via bot_gate_lib.SHIP_BYTES): a
# live script at or over this many bytes fails the cap.
SCRIPT_CAP_BYTES = 10_000

# A .gd file is a stray when it lives outside the tree's code roots
# (demo: STRAY_OK). The check judges homes by top-level folder, as it
# always has: the legitimate tops are the code roots' first segments
# plus addons/ (vendored code is a legitimate home, never a stray).
# With no declaration the roots are scripts/ + tools/data/, so the
# tops are exactly the demo's scripts / tools / addons. A tree whose
# fixture scripts legitimately live outside its roots — a
# benchmark's subject trees, a sample project — declares those
# top-level folders in design/routes.yaml's stray_ok (issue #283),
# restoring the demo's STRAY_OK as the tree's own data; the
# declaration acquits only the stray rule, never the cap or the
# duplicate-basename rule over the same files.


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _gd_files(root: Path) -> list[Path]:
    # .coupling/ is the transient partner checkout (issue #1289),
    # not this tree. Its scripts stay out of cap, the dupe
    # scan and the stray scan. stray_ok acquits the stray rule
    # only, so it is not the exclusion.
    out = []
    for dirpath, filenames in _walk(root):
        rel = _rel(root, dirpath)
        if rel == ".coupling" or rel.startswith(".coupling/"):
            continue
        for name in filenames:
            if name.endswith(".gd"):
                out.append(dirpath / name)
    return sorted(out)


# --------------------------------------------------------------------------
# script-cap — duplicate basenames, strays, and the size cap
# --------------------------------------------------------------------------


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

    With `change_base` naming a git ref, the judgement is a
    change judgement (issue #873): judged against the baseline
    at that ref, the working file read only as claims. New and
    grown debt fails; stale is reported and never taxed. Strays
    fail as they always have. The change form joins no save,
    no --baseline-base, no disabled baseline and no --limit.
    """
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "cap puts every script over it. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "scripts to cap-check")
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the code roots script-cap "
                f"judges strays against, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "code-roots-unreadable", "checked": 0},
        )
    declared_ok, problem = stray_ok(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the stray_ok folders "
                f"script-cap acquits strays in, but they could not be "
                f"read: {problem}",
                "Fix the declaration (a top-level stray_ok list of "
                "top-level folder names, e.g. stray_ok: [examples]) "
                "or remove it to judge every folder outside the code "
                "roots as a stray home. Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "stray-ok-unreadable", "checked": 0},
        )
    files = _gd_files(root)
    if not files:
        return Found(
            lines=[
                f"No .gd files under {root}.",
                "Script-cap checks a Godot tree; this one has no scripts to check.",
            ],
            fields={"checked": 0},
        )
    own = [p for p in files if _rel(root, p).split("/")[0] != "addons"]
    vendored = len(files) - len(own)
    if not own:
        # Every script in the tree is vendored: the cap examined none
        # of the project's own code, so a PASS would be vacuous
        # (issue #64). Report it plainly, like the no-scripts case.
        return Found(
            lines=[
                f"script-cap: {len(files)} .gd files under {root}, "
                "every one of them vendored under addons/.",
                "Script-cap caps the project's own scripts; there were "
                "none to check, so this is not a PASS.",
            ],
            fields={"checked": 0, "vendored": vendored, "roots": ",".join(roots)},
        )
    stray_tops = {r.split("/")[0] for r in roots} | {"addons"} | set(declared_ok)
    by_name: dict[str, list[str]] = {}
    for path in own:
        by_name.setdefault(path.name.lower(), []).append(_rel(root, path))
    dupes = sorted((name, paths) for name, paths in by_name.items() if len(paths) > 1)
    stray = sorted(
        _rel(root, path)
        for path in files
        if _rel(root, path).split("/")[0] not in stray_tops
    )
    over = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in own
         if path.stat().st_size >= limit),
        key=lambda row: (-row[0], row[1]),
    )
    band = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in own
         if limit // 2 <= path.stat().st_size < limit),
        key=lambda row: (-row[0], row[1]),
    )
    lines = [f"script-cap: {len(own)} .gd files, cap {limit} bytes"]
    if vendored:
        lines.append(f"({vendored} vendored .gd files under addons/ not capped)")
    if declared_ok:
        acquitted = sum(
            1 for path in files if _rel(root, path).split("/")[0] in declared_ok
        )
        if acquitted:
            lines.append(
                f"({acquitted} .gd files under the declared stray_ok "
                f"folders ({', '.join(declared_ok)}) are fixture code: "
                "not strays, still capped and dupe-checked)"
            )
    lines += [f"OVER\t{size}\t{rel}" for size, rel in over]
    lines += [f"BAND\t{size}\t{rel}" for size, rel in band]
    lines += [f"DUPE\t{name}\t" + " | ".join(paths) for name, paths in dupes]
    lines += [f"STRAY\t{rel}" for rel in stray]
    if not (over or dupes or stray):
        lines.append("no oversize scripts, no duplicate basenames, no strays")
    fields = {
        "checked": len(own),
        "vendored": vendored,
        "over": len(over),
        "band": len(band),
        "dupes": len(dupes),
        "stray": len(stray),
        "limit": limit,
        "roots": ",".join(roots),
    }
    over_map = {rel: size for size, rel in over}
    dupe_map = {name: list(paths) for name, paths in dupes}
    measured = {_rel(root, path): path.stat().st_size for path in own}
    sliced = limit != SCRIPT_CAP_BYTES
    if change_base is not None:
        if save_baseline:
            return Found(
                lines=lines + [
                    "--change-base judges a change against the "
                    "base's baseline; --save-baseline writes this "
                    "tree's baseline. The two do not join: the "
                    "save is a banking act, the change judgement "
                    "banks nothing. Drop one of the two. Nothing "
                    "was judged or written."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-save",
                    "change_base": change_base,
                },
            )
        if baseline_base is not None:
            return Found(
                lines=lines + [
                    "--change-base anchors the judgement on the "
                    "base's baseline and reads this tree's file "
                    "as claims; --baseline-base judges this "
                    "tree's file against a ref. The two anchors "
                    "do not join. Drop one of the two. Nothing "
                    "was judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-baseline-base",
                    "change_base": change_base,
                },
            )
        if baseline is not None and not baseline:
            return Found(
                lines=lines + [
                    "--change-base judges the change against "
                    "the baseline at the base ref, but the "
                    "baseline is disabled here (--baseline \"\"), "
                    "so there is no baseline judgement for it to "
                    "anchor. Drop one of the two. Nothing was "
                    "judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-without-baseline",
                    "change_base": change_base,
                },
            )
        if sliced:
            return Found(
                lines=lines + [
                    "--change-base judges the whole standing "
                    "baseline at the base ref under the standing "
                    "cap, and a --limit run judges under a "
                    "different cap — the two do not join. "
                    "Re-run without --limit. Nothing was judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-slice",
                    "change_base": change_base,
                },
            )
    if save_baseline:
        defect: list[str] = []
        if landing_with is not None:
            claims, problem = landing_claims(
                root, save_baseline, landing_with
            )
            if problem:
                return Found(
                    lines=lines + [problem],
                    status="FAIL",
                    fields={
                        **fields,
                        "error": "landing-claims-unreadable",
                        "baseline": save_baseline,
                        "landing_with": landing_with,
                    },
                )
            refused, defect = _write_cap_baseline_at_landing(
                root, save_baseline, over_map, dupe_map, claims,
                allowance=allow_raise,
                measured=measured,
            )
        else:
            refused = _write_cap_baseline(
                root, save_baseline, over_map, dupe_map,
                allowance=allow_raise,
                measured=measured,
            )
        if defect:
            return Found(
                lines=lines + defect + ["Nothing was written."],
                status="FAIL",
                fields={
                    **fields,
                    "error": "landing-derivation-not-idempotent",
                    "baseline": save_baseline,
                    "landing_with": landing_with,
                },
            )
        if refused:
            return Found(
                lines=lines + refused + ["Nothing was written."],
                status="FAIL",
                fields={
                    **fields,
                    "error": "baseline-raise-refused",
                    "baseline": save_baseline,
                },
            )
        # The written baseline's own count of size entries,
        # as in file-cap (issue #924).
        written_sizes, _w_dupes, _w_comps, _w_problem = (
            _load_cap_baseline(root, save_baseline)
        )
        written = len(written_sizes or {})
        if landing_with is not None:
            lines.append(
                f"baseline: re-derived at landing with "
                f"{landing_with} — wrote {written} standing "
                f"script(s) and {len(dupe_map)} duplicate "
                f"basename(s) to {save_baseline} from the merged "
                "tree's measurements, judged against the two "
                "landings' recorded claims, and verified "
                "idempotent before writing"
            )
        else:
            lines.append(
                f"baseline: wrote {written} standing "
                f"script(s) and {len(dupe_map)} duplicate basename(s) "
                f"to {save_baseline}"
            )
        if stray:
            lines.append(
                "The baseline does not cover stray files; the strays "
                "above are not baselined and still fail."
            )
        save_fields = {
            **fields,
            "baseline": save_baseline,
            "baselined": written,
            "dupes_baselined": len(dupe_map),
        }
        if landing_with is not None:
            save_fields["landing_with"] = landing_with
        return Found(
            lines=lines,
            status="FAIL" if stray else "PASS",
            fields=save_fields,
        )
    baseline_rel = SCRIPT_CAP_BASELINE if baseline is None else baseline
    if baseline_base is not None and not baseline_rel:
        return Found(
            lines=lines + [
                "--baseline-base judges the standing baseline "
                "against a git ref, but the baseline is disabled "
                "here (--baseline \"\"), so there is no baseline "
                "judgement for it to join. Drop one of the two. "
                "Nothing was judged."
            ],
            status="FAIL",
            fields={"error": "baseline-base-without-baseline"},
        )
    if baseline_base is not None and sliced:
        return Found(
            lines=lines + [
                "--baseline-base judges the whole standing "
                "baseline under the standing cap, and a --limit "
                "run judges under a different cap — the two do "
                "not join. Re-run without --limit. Nothing was "
                "judged."
            ],
            status="FAIL",
            fields={"error": "baseline-base-with-slice"},
        )
    recorded = None
    recorded_dupes = None
    change_claim_problems: list[str] = []
    if change_base is not None:
        (
            _change_state,
            recorded,
            recorded_dupes,
            _change_components,
            change_claim_problems,
            change_problem,
        ) = change_baseline(
            root, baseline_rel, change_base, dupes=True, components=False
        )
        if change_problem:
            return Found(
                lines=lines + [change_problem],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-baseline-unreadable",
                    "baseline": baseline_rel,
                    "change_base": change_base,
                },
            )
    elif baseline_rel and not sliced:
        # script-cap judges no component tier of its own; the
        # loader's component map is read and set aside — the
        # writers carry any standing component records forward
        # untouched (issue #748).
        recorded, recorded_dupes, _recorded_components, problem = (
            _load_cap_baseline(root, baseline_rel)
        )
        if problem:
            return Found(
                lines=[
                    f"script-cap: the size baseline could not be used: "
                    f"{problem}",
                    "Fix the baseline file or remove it; the standing "
                    "debt was not judged against it.",
                ],
                status="FAIL",
                fields={"error": "size-baseline-unreadable", "checked": len(own)},
            )
    if sliced and baseline_rel and (root / baseline_rel).is_file():
        lines.append(
            f"baseline: {baseline_rel} stands but was not consulted — "
            "a --limit run judges under a different cap, and the "
            "baseline records the standing debt under the declared cap"
        )
    base_problems: list[str] = []
    if baseline_base is not None:
        base_problems = baseline_base_problems(
            root, baseline_rel, baseline_base
        )
    if recorded is None:
        problems = (
            len(over) + len(dupes) + len(stray) + len(base_problems)
        )
        if base_problems:
            lines += base_problems
            fields = {**fields, "baseline_base_problems": len(base_problems)}
        if change_base is not None:
            fields = {**fields, "change_base": change_base}
        return Found(
            lines=lines,
            status="FAIL" if problems else "PASS",
            fields=fields,
        )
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
    # In the change form stale is reported, never taxed (issue
    # #873): the shrink banks at landing. Strays are not
    # baseline debt in any form and fail as they always have.
    stale_counted = (
        0
        if change_base is not None
        else len(stale) + len(d_stale)
    )
    problems = (
        len(new) + len(grown)
        + len(d_new) + len(d_grown)
        + stale_counted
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


# --------------------------------------------------------------------------
# godot-qa kit surface — dupes / unused / extract (packages/godot-qa)
# --------------------------------------------------------------------------


def _godot_qa_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the godot_qa kit (folded into the "
            "gameright-godot package), which is not importable for "
            "this Python.",
            "Install it with: python3 -m pip install gameright-godot, "
            "or run the checker standalone: python -m godot_qa.",
        ],
        fields={"godot_qa": "missing"},
    )


def dupes_check(
    root: Path,
    *,
    lang: str = "all",
    # The threshold defaults mirror godot_qa.dupes' DEFAULT_*
    # constants as literals, deliberately: the kit is imported
    # lazily (it may not be installed), so its constants cannot
    # be referenced here. The kit's numbers are the truth; if
    # they ever move, these move with them.
    min_lines: int = 4,
    min_block: int = 8,
    min_run: int = 4,
    min_clone: int = 6,
    gate: bool = False,
    gate_score: int = 12,
    top: int = 40,
) -> Found:
    """Duplicate-code sweep over a tree, via the godot-qa kit's dupes checker."""
    if top < 0:
        return Found(
            lines=[
                f"--top must be 0 or more, got {top}: a negative top "
                "slices from the end and invents elided rows that do "
                "not exist. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "negative-top", "top": top},
        )
    # The thresholds get the same refusal: a negative one counts
    # from below zero, so --min-lines -2 reported rows the default
    # (and 0, which means unset) never would — a different verdict
    # from a meaningless value (round-14 audit F1).
    for flag, key, value in (
        ("--min-lines", "min_lines", min_lines),
        ("--min-block", "min_block", min_block),
        ("--min-run", "min_run", min_run),
        ("--min-clone", "min_clone", min_clone),
        ("--gate-score", "gate_score", gate_score),
    ):
        if value < 0:
            return Found(
                lines=[
                    f"{flag} must be 0 or more, got {value}: a negative "
                    "threshold counts from below zero and reports rows "
                    "the real thresholds never would. Nothing was swept."
                ],
                status="FAIL",
                fields={"error": f"negative-{key.replace('_', '-')}", key: value},
            )
    if not root.is_dir():
        return _missing_root(root, "a tree to sweep for duplicates")
    try:
        from godot_qa import dupes as _dupes
    except ImportError:
        return _godot_qa_missing("prove dupes")
    rep = _dupes.run(
        root,
        lang=lang,
        min_lines=min_lines,
        min_block=min_block,
        min_run=min_run,
        min_clone=min_clone,
        gate=gate,
        gate_score=gate_score,
        top=top,
    )
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)


def unused_check(root: Path, *, limit: int = 24) -> Found:
    """Dead-code sweep over a tree, via the godot-qa kit's unused checker."""
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "limit slices from the end and invents elided rows "
                "that do not exist. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "a tree to sweep for dead code")
    try:
        from godot_qa import unused as _unused
    except ImportError:
        return _godot_qa_missing("prove unused")
    rep = _unused.run(root, limit=limit)
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)


def extract_check(
    root: Path,
    *,
    key: str | None = None,
    owner: str | None = None,
    new_module: str | None = None,
    limit: int = SCRIPT_CAP_BYTES,
    lang: str = "all",
    # The threshold defaults mirror godot_qa.dupes' DEFAULT_*
    # constants as literals, deliberately — see dupes_check.
    min_lines: int = 4,
    min_block: int = 8,
    min_run: int = 4,
    min_clone: int = 6,
    gate_score: int = 12,
) -> Found:
    """Judge one named extraction against the demo's gated flow.

    The proposal is a dupes cluster (by the key `prove dupes
    --gate` prints) plus one receiving owner; the gates and their
    judging reads are godot_qa.extract's. Read-only: the verdict
    rules on the proposal, nothing is moved."""
    if not key:
        return Found(
            lines=[
                "--key names the dupes cluster to judge (the keys "
                "`gameright prove dupes --gate` prints). Without one "
                "there is no proposal to judge. Nothing was measured."
            ],
            status="FAIL",
            fields={"error": "no-key"},
        )
    # The thresholds and the floor get dupes' refusal: a negative
    # one counts from below zero and judges a different proposal
    # than the values name.
    for flag, field, value in (
        ("--limit", "limit", limit),
        ("--min-lines", "min_lines", min_lines),
        ("--min-block", "min_block", min_block),
        ("--min-run", "min_run", min_run),
        ("--min-clone", "min_clone", min_clone),
        ("--gate-score", "gate_score", gate_score),
    ):
        if value < 0:
            return Found(
                lines=[
                    f"{flag} must be 0 or more, got {value}: a negative "
                    "value counts from below zero and judges rows the "
                    "real values never would. Nothing was judged."
                ],
                status="FAIL",
                fields={"error": f"negative-{field.replace('_', '-')}", field: value},
            )
    if limit == 0:
        return Found(
            lines=[
                "--limit must be 1 or more, got 0: a floor of 0 bytes "
                "refuses every owner before the gates are read. "
                "Nothing was judged."
            ],
            status="FAIL",
            fields={"error": "zero-limit", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "a tree to judge an extraction in")
    try:
        from godot_qa import extract as _extract
    except ImportError:
        return _godot_qa_missing("prove extract")
    rep = _extract.run(
        root,
        key=key,
        owner=owner,
        new_module=new_module,
        limit=limit,
        lang=lang,
        min_lines=min_lines,
        min_block=min_block,
        min_run=min_run,
        min_clone=min_clone,
        gate_score=gate_score,
    )
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def _raise_allowance(
    ctx, save_baseline: str | None
) -> tuple[tuple[str, str] | None, Found | None]:
    """(allowance, refusal) — the #472 raise flags, validated at
    the command boundary: --allow-raise and --raise-issue are a
    pair, and the pair only means anything with --save-baseline
    (it authorises a re-save's upward moves, recorded on the
    entries it moves). The generic half carries the same helper
    in gameright.prove; the packages stay independent."""
    reason = getattr(ctx.args, "allow_raise", None)
    issue = getattr(ctx.args, "raise_issue", None)
    if reason is None and issue is None:
        return None, None
    if not save_baseline:
        return None, Found(
            lines=[
                "--allow-raise authorises a re-save's upward "
                "moves and records them on the entries it moves; "
                "without --save-baseline there is no re-save for "
                "it to authorise. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "allow-raise-without-save"},
        )
    if reason is None or issue is None:
        return None, Found(
            lines=[
                "--allow-raise and --raise-issue are a pair: the "
                "reason the raise is deliberate and the issue "
                "that authorises it are both recorded on the "
                "entry. Supply both. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "allow-raise-incomplete"},
        )
    return (reason, issue), None


def _landing_ref(
    ctx, save_baseline: str | None
) -> tuple[str | None, Found | None]:
    """(ref, refusal) — the #661 landing flag, validated at the
    command boundary: --landing-with names the incoming side
    of the merge a baseline save lands with, and it only means
    anything with --save-baseline (the derivation it selects
    is a save). The generic half carries the same helper in
    gameright.prove; the packages stay independent."""
    ref = getattr(ctx.args, "landing_with", None) or None
    if ref is None:
        return None, None
    if not save_baseline:
        return None, Found(
            lines=[
                "--landing-with names the incoming ref a "
                "baseline save is derived at landing with; "
                "without --save-baseline there is no save for "
                "it to derive. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "landing-without-save"},
        )
    return ref, None


def script_cap_cmd(ctx) -> tuple[str, dict]:
    limit = int(getattr(ctx.args, "limit", SCRIPT_CAP_BYTES) or SCRIPT_CAP_BYTES)
    save_baseline = getattr(ctx.args, "save_baseline", None) or None
    allowance, refused = _raise_allowance(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    landing_with, refused = _landing_ref(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    if save_baseline and limit != SCRIPT_CAP_BYTES:
        return _emit(
            ctx,
            Found(
                lines=[
                    "--save-baseline does not take a --limit override: "
                    "the baseline records the whole standing debt under "
                    "the declared cap, and an override would record "
                    "debt judged under a different cap as if it were "
                    "the whole. Re-run without --limit. Nothing was "
                    "written."
                ],
                status="FAIL",
                fields={"error": "save-baseline-with-slice"},
            ),
        )
    found = script_cap(
        _root(ctx),
        limit=limit,
        baseline=getattr(ctx.args, "baseline", None),
        save_baseline=save_baseline,
        allow_raise=allowance,
        baseline_base=getattr(ctx.args, "baseline_base", None) or None,
        landing_with=landing_with,
        change_base=getattr(ctx.args, "change_base", None) or None,
    )
    # A save is an act, not a gate: the gate-off wrap stands
    # only on the read form (issue #1751).
    if not save_baseline and gate_off(_root(ctx), "script-cap"):
        found = measured_not_blocking(found, "script-cap")
    return _emit(ctx, found)


def dupes_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        dupes_check(
            _root(ctx),
            lang=str(getattr(ctx.args, "lang", "all") or "all"),
            min_lines=int(getattr(ctx.args, "min_lines", 4) or 4),
            min_block=int(getattr(ctx.args, "min_block", 8) or 8),
            min_run=int(getattr(ctx.args, "min_run", 4) or 4),
            min_clone=int(getattr(ctx.args, "min_clone", 6) or 6),
            gate=bool(getattr(ctx.args, "gate", False)),
            gate_score=int(getattr(ctx.args, "gate_score", 12) or 12),
            top=int(getattr(ctx.args, "top", 40) or 40),
        ),
    )


def extract_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        extract_check(
            _root(ctx),
            key=str(getattr(ctx.args, "key", "") or "") or None,
            owner=str(getattr(ctx.args, "owner", "") or "") or None,
            new_module=str(getattr(ctx.args, "new_module", "") or "") or None,
            # No `or SCRIPT_CAP_BYTES` here: an explicit --limit 0
            # must reach extract_check's refusal, not be silently
            # replaced by the default.
            limit=int(
                getattr(ctx.args, "limit", None)
                if getattr(ctx.args, "limit", None) is not None
                else SCRIPT_CAP_BYTES
            ),
            lang=str(getattr(ctx.args, "lang", "all") or "all"),
            min_lines=int(getattr(ctx.args, "min_lines", 4) or 4),
            min_block=int(getattr(ctx.args, "min_block", 8) or 8),
            min_run=int(getattr(ctx.args, "min_run", 4) or 4),
            min_clone=int(getattr(ctx.args, "min_clone", 6) or 6),
            gate_score=int(getattr(ctx.args, "gate_score", 12) or 12),
        ),
    )


def unused_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        unused_check(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", 24) or 24),
        ),
    )


# --------------------------------------------------------------------------
# gdtoolkit surface — format / style (issue #1005)
# --------------------------------------------------------------------------
#
# The hygiene kit's other half enters through the deps machinery,
# not around it (issue #1005's stated form): gdformat and gdlint
# are declared external programs of this toolset (its data/deps.toml),
# resolved through the deps machinery's own finder, and the two
# checks below are thin read-only surfaces over them, stated
# the way dupes and unused are — findings are the result. There is
# deliberately no fixing form: reformatting a tree is the author's
# act, run through gdformat itself, never a registry command's
# side effect. A machine without gdtoolkit gets the deps
# machinery's own named state — declared, not installed — as an
# INFO, never a crash and never a silent pass.


def _gdtool_missing(what: str, program: str) -> Found:
    return Found(
        lines=[
            f"{what} needs {program}, a declared external program "
            "of the godot toolset (from gdtoolkit), which is not "
            "installed on this machine — declared, not installed, "
            "so nothing was checked.",
            "Install it with: python3 -m pip install gdtoolkit, "
            "keeping its scripts on PATH; `gameright prove deps` "
            "reports the declaration against this machine.",
        ],
        fields={program: "missing"},
    )


def _gdtool_refusal(
    what: str, *, limit: int, timeout: int
) -> Found | None:
    """The two checks' shared argument refusals, in the siblings'
    plain words: a negative limit slices invented rows into the
    report, and a negative timeout expires before the program
    starts, so either would report a verdict the values never
    named. Nothing is run."""
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "limit slices from the end and invents elided rows "
                "that do not exist. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if timeout < 0:
        return Found(
            lines=[
                f"--timeout must be 0 or more, got {timeout}: a "
                "negative timeout expires before the program "
                "starts, so the run would report a timeout that "
                "never happened. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-timeout", "timeout": timeout},
        )
    return None


def _run_gdtool(
    exe: Path, argv: list[str], root: Path, timeout: int
) -> tuple[int | None, str, str, bool]:
    """Run one gdtoolkit program over the tree, capturing output.

    Returns (exit code, stdout, stderr, timed out); the exit code
    is None on a timeout or an OS-level launch failure, whose text
    rides in stderr. The gates' runner discipline: the run is
    bounded, stdin is closed, a timeout kills only this run."""
    try:
        proc = subprocess.run(
            [str(exe), *argv],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        return proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
        err = exc.stderr
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        return None, "", err or "", True
    except OSError as exc:
        return None, "", str(exc), False


def _gdtool_gate(
    root: Path, program: str, what: str, root_what: str
) -> tuple[Found | None, Path | None, list[str]]:
    """The two checks' shared spine: the root stands, the tree's
    scripts are gathered, the declared program is resolved.

    Returns (early, exe, rels): a non-None ``early`` is the result
    to return as-is (the root missing, no scripts to judge, or the
    program declared-but-not-installed); otherwise ``exe`` is the
    program to run over the root-relative paths ``rels``."""
    if not root.is_dir():
        return _missing_root(root, root_what), None, []
    files = _gd_files(root)
    if not files:
        return (
            Found(
                lines=[
                    f"no GDScript files under {root} — nothing for "
                    f"{what} to read."
                ],
                status="PASS",
                fields={"files": 0},
            ),
            None,
            [],
        )
    exe = find_program(program)
    if exe is None:
        return _gdtool_missing(what, program), None, []
    return None, exe, [_rel(root, p) for p in files]


def _gdtool_timeout(
    what: str, program: str, timeout: int, files: int
) -> Found:
    return Found(
        lines=[
            f"{what}: {program} did not finish within {timeout} "
            "seconds, so nothing was judged. Raise --timeout if "
            "the tree is large."
        ],
        status="FAIL",
        fields={"error": "timeout", "timeout": timeout, "files": files},
    )


def _gdtool_unattributed(
    what: str, program: str, err: str, files: int
) -> Found:
    """The program failed without naming a file: the failure is
    reported with the program's own words, never passed over."""
    lines = [
        f"{what}: {program} did not run to a verdict and named no "
        "file; its own output follows. Nothing was judged."
    ]
    lines += [_clip(l) for l in err.splitlines() if l.strip()][:8]
    return Found(
        lines=lines,
        status="FAIL",
        fields={"error": "tool-failed", "files": files},
    )


def _unreadable(err_lines: list[str], rels: list[str]) -> dict[str, str]:
    """Parse-error blocks in a gdtoolkit program's stderr.

    Both programs print an unparseable file as a block headed by
    the file's path alone on a line (``<path>:``), the offending
    source and its caret under it, then the parser's complaint.
    Returns {rel: complaint} for the files so named, the complaint
    being the block's first ``Unexpected ...`` line where one
    stands, else a plain statement that the file did not parse."""
    out: dict[str, str] = {}
    wanted = set(rels)
    for i, line in enumerate(err_lines):
        head = line.strip()
        if head.endswith(":") and head[:-1] in wanted:
            rel = head[:-1]
            complaint = "the program could not parse this file"
            for follow in err_lines[i + 1 : i + 14]:
                text = follow.strip()
                if text.startswith(("Unexpected", "ERROR")):
                    complaint = text
                    break
            out[rel] = complaint
    return out


def _elide(rows: list[str], limit: int) -> list[str]:
    """Cap the printed rows at ``limit``; the counts in the result
    fields always cover all (the unused check's elision form)."""
    if len(rows) <= limit:
        return rows
    return rows[:limit] + [
        f"... {len(rows) - limit} more rows (raise --limit to see "
        "them; the counts cover all)"
    ]


def format_check(
    root: Path, *, limit: int = 24, timeout: int = 120
) -> Found:
    """Format check over a tree, via gdformat's --check reading.

    Read-only: gdformat is asked what it *would* reformat and the
    findings are the result; no file is ever written. A file the
    program cannot parse files as UNREADABLE with the parser's
    complaint — a tree's formatting state includes the files its
    formatter cannot read."""
    refusal = _gdtool_refusal("prove format", limit=limit, timeout=timeout)
    if refusal is not None:
        return refusal
    early, exe, rels = _gdtool_gate(
        root, "gdformat", "prove format", "a tree to check the formatting of"
    )
    if early is not None:
        return early
    code, _out, err, timed_out = _run_gdtool(
        exe, ["--check", *rels], root, timeout
    )
    if timed_out:
        return _gdtool_timeout("prove format", "gdformat", timeout, len(rels))
    err_lines = err.splitlines()
    reformat = [
        line[len("would reformat ") :]
        for line in err_lines
        if line.startswith("would reformat ")
    ]
    unreadable = _unreadable(err_lines, rels)
    rows = [f"FORMAT\t{rel}" for rel in reformat]
    rows += [
        f"UNREADABLE\t{rel}\t{_clip(complaint)}"
        for rel, complaint in sorted(unreadable.items())
    ]
    if code is None or (code != 0 and not rows):
        return _gdtool_unattributed(
            "prove format", "gdformat", err, len(rels)
        )
    return Found(
        lines=_elide(rows, limit),
        status="FAIL" if rows else "PASS",
        fields={
            "files": len(rels),
            "reformat": len(reformat),
            "unreadable": len(unreadable),
        },
    )


_STYLE_ROW = re.compile(r"^(.+):(\d+): Error: (.*) \(([^()]*)\)$")


def style_check(
    root: Path, *, limit: int = 24, timeout: int = 120
) -> Found:
    """Style lint over a tree, via gdlint.

    Read-only: gdlint's findings are the result, each row carrying
    the file, the line, the rule that fired and its words. A file
    the program cannot parse files as UNREADABLE, as in the format
    check. The tree's own gdlintrc, where one stands at its root,
    is the program's to read — the lint judges by the tree's
    declared rules, not by a second set of ours."""
    refusal = _gdtool_refusal("prove style", limit=limit, timeout=timeout)
    if refusal is not None:
        return refusal
    early, exe, rels = _gdtool_gate(
        root, "gdlint", "prove style", "a tree to lint"
    )
    if early is not None:
        return early
    code, _out, err, timed_out = _run_gdtool(exe, rels, root, timeout)
    if timed_out:
        return _gdtool_timeout("prove style", "gdlint", timeout, len(rels))
    err_lines = err.splitlines()
    wanted = set(rels)
    problems: list[tuple[str, int, str, str]] = []
    for line in err_lines:
        m = _STYLE_ROW.match(line)
        if m and m.group(1) in wanted:
            problems.append(
                (m.group(1), int(m.group(2)), m.group(4), m.group(3))
            )
    unreadable = _unreadable(err_lines, rels)
    rows = [
        f"STYLE\t{rel}:{n}\t{rule}\t{_clip(message)}"
        for rel, n, rule, message in problems
    ]
    rows += [
        f"UNREADABLE\t{rel}\t{_clip(complaint)}"
        for rel, complaint in sorted(unreadable.items())
    ]
    if code is None or (code != 0 and not rows):
        return _gdtool_unattributed("prove style", "gdlint", err, len(rels))
    return Found(
        lines=_elide(rows, limit),
        status="FAIL" if rows else "PASS",
        fields={
            "files": len(rels),
            "problems": len(problems),
            "unreadable": len(unreadable),
        },
    )


def format_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        format_check(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", 24) or 24),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
        ),
    )


def style_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        style_check(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", 24) or 24),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
        ),
    )
