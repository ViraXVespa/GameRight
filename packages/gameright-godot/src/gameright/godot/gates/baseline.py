from __future__ import annotations
from .warnlog import WarnFinding


# Kinds that never enter a baseline's diffable set: env artifacts are
# this machine, not the tree; leaks are the demo's exclusion — their
# counts vary run to run, so a leak row can neither stand in a baseline
# nor fail a diff as new (demo: the diffable set is the non-leak rows).
_NON_DIFFABLE_KINDS = ("env-artifact", "leak")


def _baseline_rows(findings: list[WarnFinding], area: str = "") -> list[dict]:
    """Baseline rows for one area of the scan: the diffable findings,
    each recorded against the area (the run — import, boot) that
    produced it. Rows from an older, unscoped baseline carry no area;
    ``_baseline_diff`` reads those as the legacy pool."""
    return [
        {"area": area, **f.row()}
        for f in findings
        if f.kind not in _NON_DIFFABLE_KINDS
    ]


def _merge_area_findings(
    findings_by_area: dict[str, list[WarnFinding]],
) -> list[WarnFinding]:
    """The scan's findings as one list for the report and the
    no-baseline verdict: de-duplicated across areas by finding key,
    counts summed — the same list the pre-scoping scan built by
    parsing the runs' joined output."""
    merged: dict[tuple[str, str, str], WarnFinding] = {}
    for area_findings in findings_by_area.values():
        for finding in area_findings:
            if finding.key in merged:
                merged[finding.key].count += finding.count
            else:
                merged[finding.key] = WarnFinding(
                    kind=finding.kind, msg=finding.msg, norm=finding.norm,
                    site=finding.site, count=finding.count,
                )
    return sorted(merged.values(), key=lambda f: (f.kind, f.norm, f.site))


def _row_key(row: dict) -> tuple[str, str, str]:
    return (str(row.get("kind")), str(row.get("norm")), str(row.get("site")))


def _baseline_diff(
    base_data: list[dict],
    rows_by_area: dict[str, list[dict]],
    clean_areas: set[str],
) -> tuple[list[dict], list[dict], list[str]]:
    """Diff the current scan's rows against a saved baseline, per area
    (demo: the non-leak diff — NEW and FIXED, failing only on NEW).

    A current row is NEW when neither its own area's baseline rows nor
    the legacy pool holds it. A scoped baseline row is FIXED when its
    area ran cleanly in this scan and the finding no longer stands
    there; rows whose area did not run cleanly are not judged — an
    area that did not run cannot report fixes. Legacy rows (no area:
    baselines saved before per-area scoping) match findings in any
    area and are never reported FIXED; the notes name every one of
    these shapes plainly rather than letting a scope pass silently.
    """
    scoped: dict[str, dict[tuple[str, str, str], dict]] = {}
    legacy: dict[tuple[str, str, str], dict] = {}
    undiffable = 0
    for row in base_data:
        if str(row.get("kind")) in _NON_DIFFABLE_KINDS:
            undiffable += 1
            continue
        area = str(row.get("area") or "")
        if area:
            scoped.setdefault(area, {})[_row_key(row)] = row
        else:
            legacy[_row_key(row)] = row

    current: dict[str, dict[tuple[str, str, str], dict]] = {
        area: {_row_key(r): r for r in rows}
        for area, rows in rows_by_area.items()
    }

    new_rows: list[dict] = []
    for area, rows in rows_by_area.items():
        area_keys = scoped.get(area, {})
        for row in rows:
            key = _row_key(row)
            if key not in area_keys and key not in legacy:
                new_rows.append(row)

    fixed_rows: list[dict] = []
    unjudged: dict[str, int] = {}
    for area, rows in scoped.items():
        if area not in clean_areas:
            unjudged[area] = len(rows)
            continue
        here = current.get(area, {})
        # Rebuilt from the key, not the file's dict: a hand-written
        # baseline row may carry non-string or missing fields, and
        # the report renders these rows directly.
        fixed_rows += [
            {"area": area, "kind": k[0], "norm": k[1], "site": k[2]}
            for k in rows
            if k not in here
        ]

    notes: list[str] = []
    if undiffable:
        notes.append(
            f"baseline holds {undiffable} row(s) of kinds that are "
            "never diffed (env artifacts and leaks — this machine and "
            "run-to-run counts, not the tree); they are neither new "
            "nor fixed here."
        )
    if legacy:
        notes.append(
            f"baseline holds {len(legacy)} row(s) with no area — they "
            "predate per-area scoping: they match findings in any area "
            "(so those findings are not new) and are never reported "
            "fixed. Re-save the baseline (--save-baseline) to scope it."
        )
    if unjudged:
        names = ", ".join(
            f"{area} ({count})" for area, count in sorted(unjudged.items())
        )
        notes.append(
            f"not judged: baseline rows in area(s) {names} — those "
            "areas did not run cleanly in this scan, so their rows "
            "are neither new nor fixed."
        )
    if not legacy:
        for area, rows in rows_by_area.items():
            if rows and area not in scoped:
                notes.append(
                    f"area '{area}' has no rows in the baseline — its "
                    f"{len(rows)} finding(s) count as new (the area "
                    "was clean, or did not run, when the baseline "
                    "was saved)."
                )
    return new_rows, fixed_rows, notes
