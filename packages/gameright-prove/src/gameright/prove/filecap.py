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
    _write_cap_baseline,
    _write_cap_baseline_at_landing,
    baseline_base_problems,
    change_baseline,
    landing_claims,
)


# --------------------------------------------------------------------------
# file-cap — per-type size cap and duplicate basenames (issue #101)
# --------------------------------------------------------------------------


def _typed_files(root: Path, roots: list[str], exts: tuple[str, ...]) -> list[Path]:
    """Files of one type the repository carries, sorted.

    Every carried file of the type counts, wherever it lives
    (tools/, benchmarks/, a root tests/), and an ignored file
    such as a build copy never does (issue #1942). Where git
    cannot list the tree, the walk over the code roots stands
    as before."""
    carried = repo_files(root)
    if carried is not None:
        return sorted(
            root / rel
            for rel in carried
            if rel.lower().endswith(exts) and (root / rel).is_file()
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
    --baseline-base, no disabled baseline and no slice."""
    if limit is not None and limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "cap puts every file over it. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if limit is not None and not type_name:
        return Found(
            lines=[
                "--limit overrides one type's cap, but no --type "
                "names which: each configured type carries its own "
                "limit, so a bare override has nothing honest to "
                "apply to. Name the type, e.g. "
                "--type python --limit 12000. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "limit-without-type", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "files to cap-check")
    types, problem = file_types(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the file types file-cap "
                f"checks, but they could not be read: {problem}",
                "Fix the declaration (a top-level file_types mapping "
                "of type name to extensions, limit and dupe scope) "
                "or remove it to use the default types (python .py, "
                f"gdscript .gd; {FILE_CAP_BYTES} bytes each). "
                "Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "file-types-unreadable", "checked": 0},
        )
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the code roots file-cap "
                f"checks under, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "code-roots-unreadable", "checked": 0},
        )
    components, problem = file_components(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the components "
                f"file-cap totals, but they could not be read: {problem}",
                "Fix the declaration (a top-level file_components "
                "mapping of component name to its path patterns) "
                "or remove it to run without the component tier. "
                "Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "file-components-unreadable", "checked": 0},
        )
    if type_name:
        selected = [entry for entry in types if entry.name == type_name]
        if not selected:
            known = ", ".join(entry.name for entry in types)
            return Found(
                lines=[
                    f"--type {type_name} names no configured file "
                    f"type: this tree configures {known}. Nothing "
                    "was checked."
                ],
                status="FAIL",
                fields={"error": "unknown-type", "type": type_name},
            )
        types = selected
    if limit is not None:
        types = [entry._replace(limit=limit) for entry in types]

    lines: list[str] = []
    over_rows: list[tuple[int, str, str, int]] = []
    band_rows: list[tuple[int, str, str, int]] = []
    dupe_rows: list[tuple[str, str, list[str]]] = []
    sized: dict[str, int] = {}
    checked = 0
    for entry in types:
        files = _typed_files(root, roots, entry.extensions)
        checked += len(files)
        lines.append(
            f"{entry.name} ({', '.join(entry.extensions)}): "
            f"{len(files)} file(s), cap {entry.limit} bytes, "
            f"dupes {entry.dupes}"
        )
        floor = band_floor(entry)
        by_key: dict[tuple[str, str], list[str]] = {}
        for path in files:
            size = path.stat().st_size
            sized[_rel(root, path)] = size
            if size >= entry.limit:
                over_rows.append((size, _rel(root, path), entry.name, entry.limit))
            elif size >= floor:
                band_rows.append((size, _rel(root, path), entry.name, entry.limit))
            if entry.dupes == "off":
                continue
            base = path.name.lower()
            if base in entry.dupe_allow:
                continue
            # "roots" keys on the basename alone; "package" keys
            # on the directory too, so a basename only counts
            # against files beside it.
            key = (str(path.parent), base) if entry.dupes == "package" else ("", base)
            by_key.setdefault(key, []).append(_rel(root, path))
        for (_where, base), paths in sorted(by_key.items()):
            if len(paths) > 1:
                dupe_rows.append((base, entry.name, paths))
    if not checked:
        wanted = ", ".join(
            f"{entry.name} ({', '.join(entry.extensions)})" for entry in types
        )
        return Found(
            lines=[
                f"No files of the configured types ({wanted}) under "
                f"the code roots ({', '.join(roots)}) in {root}.",
                "File-cap examined nothing, so this is not a PASS: "
                "point the tree's code_roots at its code, or declare "
                "its file types in design/routes.yaml.",
            ],
            fields={"checked": 0, "roots": ",".join(roots)},
        )
    over_rows.sort(key=lambda row: (-row[0], row[1]))
    band_rows.sort(key=lambda row: (-row[0], row[1]))
    lines += [
        f"OVER\t{size}\t{rel} ({name}, cap {cap} bytes)"
        for size, rel, name, cap in over_rows
    ]
    lines += [
        f"BAND\t{size}\t{rel} ({name}, cap {cap} bytes)"
        for size, rel, name, cap in band_rows
    ]
    lines += [
        f"DUPE\t{base}\t" + " | ".join(paths) + f" ({name})"
        for base, name, paths in dupe_rows
    ]
    header = (
        f"file-cap: {checked} file(s) of {len(types)} type(s) "
        + (
            " carried by the repository"
            if repo_files(root) is not None
            else f" under {', '.join(roots)}"
        )
    )
    if not (over_rows or dupe_rows):
        lines.append("no oversize files, no duplicate basenames")
    fields = {
        "checked": checked,
        "types": len(types),
        "over": len(over_rows),
        "band": len(band_rows),
        "dupes": len(dupe_rows),
        "roots": ",".join(roots),
    }
    over_map = {rel: size for size, rel, _name, _cap in over_rows}
    dupe_map: dict[str, list[str]] = {}
    for base, _name, paths in dupe_rows:
        dupe_map[base] = sorted(set(dupe_map.get(base, [])) | set(paths))
    sliced = type_name is not None or limit is not None
    # The component tier's totals (issue #748): each declared
    # component's files summed whole, from the same walk the
    # caps judged — a file in several components counts toward
    # each, as components are independent totals. A sliced run
    # totals nothing: its walk covers a slice of the types, so
    # its totals would state a part as if it were the
    # subsystem.
    component_totals: dict[str, int] = {}
    component_members: dict[str, list[str]] = {}
    if components and not sliced:
        for component in components:
            matched = [
                (rel, size)
                for rel, size in sized.items()
                if any(
                    fnmatch.fnmatchcase(rel, pattern)
                    for pattern in component.patterns
                )
            ]
            component_totals[component.name] = sum(
                size for _rel_path, size in matched
            )
            component_members[component.name] = [
                rel for rel, _size in matched
            ]
            lines.append(
                f"COMPONENT\t{component_totals[component.name]}\t"
                f"{component.name} ({len(matched)} file(s))"
            )
        fields["components"] = len(component_totals)
    if change_base is not None:
        if save_baseline:
            return Found(
                lines=[header] + lines + [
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
                lines=[header] + lines + [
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
                lines=[header] + lines + [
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
                lines=[header] + lines + [
                    "--change-base judges the whole standing "
                    "baseline at the base ref, and a "
                    "--type/--limit run judges a slice of the "
                    "tree — the two do not join. Re-run without "
                    "--type/--limit. Nothing was judged."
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
                    lines=[header] + lines + [problem],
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
                components=None if sliced else component_totals,
                measured=sized,
                component_members=(
                    None if sliced else component_members
                ),
            )
        else:
            refused = _write_cap_baseline(
                root, save_baseline, over_map, dupe_map,
                allowance=allow_raise,
                components=None if sliced else component_totals,
                measured=sized,
            )
        if defect:
            return Found(
                lines=[header] + lines + defect + ["Nothing was written."],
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
                lines=[header] + lines + refused + ["Nothing was written."],
                status="FAIL",
                fields={
                    **fields,
                    "error": "baseline-raise-refused",
                    "baseline": save_baseline,
                    "remedy": _raise_refusal_remedy(allow_raise),
                },
            )
        # The written baseline's own count of size entries —
        # the tracked universe (issue #924) can stand wider
        # than the over map, and the report names what was
        # written, read back from the file itself.
        written_sizes, _w_dupes, _w_comps, _w_problem = (
            _load_cap_baseline(root, save_baseline)
        )
        written = len(written_sizes or {})
        if landing_with is not None:
            lines.append(
                f"baseline: re-derived at landing with "
                f"{landing_with} — wrote {written} standing "
                f"file(s) and {len(dupe_map)} duplicate "
                f"basename(s) to {save_baseline} from the merged "
                "tree's measurements, judged against the two "
                "landings' recorded claims, and verified "
                "idempotent before writing"
                + (
                    f"; {len(component_totals)} component "
                    "total(s) banked with them"
                    if component_totals
                    else ""
                )
            )
            return Found(
                lines=[header] + lines,
                status="PASS",
                fields={
                    **fields,
                    "baseline": save_baseline,
                    "baselined": written,
                    "dupes_baselined": len(dupe_map),
                    "landing_with": landing_with,
                },
            )
        lines.append(
            f"baseline: wrote {written} standing file(s) and "
            f"{len(dupe_map)} duplicate basename(s) "
            f"to {save_baseline}"
            + (
                f"; {len(component_totals)} component total(s) "
                "banked with them"
                if component_totals
                else ""
            )
        )
        return Found(
            lines=[header] + lines,
            status="PASS",
            fields={
                **fields,
                "baseline": save_baseline,
                "baselined": written,
                "dupes_baselined": len(dupe_map),
            },
        )
    baseline_rel = FILE_CAP_BASELINE if baseline is None else baseline
    if baseline_base is not None and not baseline_rel:
        return Found(
            lines=[header] + [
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
            lines=[header] + [
                "--baseline-base judges the whole standing "
                "baseline, and a --type/--limit run judges a "
                "slice of the tree — the two do not join. Re-run "
                "without --type/--limit. Nothing was judged."
            ],
            status="FAIL",
            fields={"error": "baseline-base-with-slice"},
        )
    recorded = None
    recorded_dupes = None
    recorded_components = None
    change_claim_problems: list[str] = []
    if change_base is not None:
        (
            _change_state,
            recorded,
            recorded_dupes,
            recorded_components,
            change_claim_problems,
            change_problem,
        ) = change_baseline(root, baseline_rel, change_base, dupes=True)
        if change_problem:
            return Found(
                lines=[header] + lines + [change_problem],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-baseline-unreadable",
                    "baseline": baseline_rel,
                    "change_base": change_base,
                },
            )
    elif baseline_rel and not sliced:
        recorded, recorded_dupes, recorded_components, problem = (
            _load_cap_baseline(root, baseline_rel)
        )
        if problem:
            return Found(
                lines=[
                    f"file-cap: the size baseline could not be used: {problem}",
                    "Fix the baseline file or remove it; the standing "
                    "debt was not judged against it.",
                ],
                status="FAIL",
                fields={"error": "size-baseline-unreadable", "checked": checked},
            )
    if sliced and baseline_rel and (root / baseline_rel).is_file():
        lines.append(
            f"baseline: {baseline_rel} stands but was not consulted — "
            "a --type/--limit run judges a slice, and the baseline "
            "records the whole standing debt"
        )
    base_problems: list[str] = []
    if baseline_base is not None:
        base_problems = baseline_base_problems(
            root, baseline_rel, baseline_base
        )
    if recorded is None:
        problems = len(over_rows) + len(dupe_rows) + len(base_problems)
        if base_problems:
            lines += base_problems
            fields = {**fields, "baseline_base_problems": len(base_problems)}
        if change_base is not None:
            fields = {**fields, "change_base": change_base}
        return Found(
            lines=[header] + lines,
            status="FAIL" if problems else "PASS",
            fields=fields,
        )
    standing, new, grown, stale = _baseline_split(over_map, recorded, sized)
    if change_base is not None:
        lines += _change_baseline_lines(
            "file-cap", baseline_rel, change_base, recorded,
            standing, new, grown, stale, sized,
        )
    else:
        lines += _baseline_lines(
            "file-cap", baseline_rel, recorded, standing, new, grown, stale, sized
        )
    d_standing, d_new, d_grown, d_stale = _dupe_split(dupe_map, recorded_dupes)
    if recorded_dupes or dupe_map:
        if change_base is not None:
            lines += _change_dupe_baseline_lines(
                "file-cap",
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
                "file-cap",
                baseline_rel,
                recorded_dupes,
                d_standing,
                d_new,
                d_grown,
                d_stale,
                dupe_map,
            )
    c_standing: dict[str, int] = {}
    c_new: dict[str, int] = {}
    c_grown: dict[str, int] = {}
    c_stale: dict[str, int] = {}
    if recorded_components or component_totals:
        c_standing, c_new, c_grown, c_stale = _baseline_split(
            component_totals, recorded_components or {}
        )
        if change_base is not None:
            lines += _change_component_baseline_lines(
                "file-cap",
                baseline_rel,
                change_base,
                recorded_components or {},
                c_standing,
                c_new,
                c_grown,
                c_stale,
                component_totals,
            )
        else:
            lines += _component_baseline_lines(
                "file-cap",
                baseline_rel,
                recorded_components or {},
                c_standing,
                c_new,
                c_grown,
                c_stale,
                component_totals,
            )
    lines += base_problems
    lines += change_claim_problems
    # In the change form stale is reported, never taxed (issue
    # #873): the shrink banks at landing, so only the change's
    # own debt — new, grown, and claims its records do not
    # cover — fails the run.
    stale_counted = (
        0
        if change_base is not None
        else len(stale) + len(d_stale) + len(c_stale)
    )
    problems = (
        len(new) + len(grown)
        + len(d_new) + len(d_grown)
        + len(c_new) + len(c_grown)
        + stale_counted
        + len(base_problems)
        + len(change_claim_problems)
    )
    fields = _baseline_fields(fields, baseline_rel, standing, new, grown, stale)
    fields = _dupe_baseline_fields(fields, d_standing, d_new, d_grown, d_stale)
    if recorded_components or component_totals:
        fields = _component_baseline_fields(
            fields, c_standing, c_new, c_grown, c_stale
        )
    if base_problems:
        fields["baseline_base_problems"] = len(base_problems)
    if change_base is not None:
        fields["change_base"] = change_base
        if change_claim_problems:
            fields["change_claim_problems"] = len(change_claim_problems)
    return Found(
        lines=[header] + lines,
        status="FAIL" if problems else "PASS",
        fields=fields,
    )
