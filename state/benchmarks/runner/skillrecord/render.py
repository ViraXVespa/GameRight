from __future__ import annotations
from pathlib import Path
from . import rows as _rows_pkg
from .rows import ARMS, COVERAGE_FILE, RUNS_FILE, SUMMARY_FILE, _load


def _median(values: list[int]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2


def render_summary(run_rows: list[dict], coverage_rows: list[dict]) -> str:
    lines = [
        "# Skills benchmark summary",
        "",
        "Rendered by `runner/skillrecord.py render` from the "
        "skill rows — their home is the design database's State "
        "schema at the recorders' standing directory, the file "
        "form at a caller-named directory. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the #110/#188 "
        "bar). Medians are over completed runs at n>=3; below that the "
        "runs are listed, not summarised.",
        "",
        "Scope: the operations are measured on the programme's "
        "fixture trees — the pack fixtures and the singles slices "
        "cut from them; these figures measure performance on trees "
        "like the fixtures, not on a real adopter's repo.",
        "",
        "## Coverage",
        "",
        "| Operation | Skill | State |",
        "|---|---|---|",
    ]
    latest: dict[str, dict] = {}
    for row in coverage_rows:
        latest[row["operation"]] = row
    for operation in sorted(latest):
        row = latest[operation]
        lines.append(f"| {operation} | {row['skill'] or '—'} | {row['state']} |")
    lines += [
        "",
        "Custody, stated once where the two sections meet: an "
        "operation stated unmeasured in Coverage has no "
        "fixture and ground truth in custody, whatever runs stand "
        "under its name in Runs below. Those runs are programme "
        "history — they measured what they measured when they "
        "ran — and no current grade stands against a custody "
        "ground truth for the operation. Coverage states "
        "custody, not history.",
        "",
        "## Runs",
        "",
    ]
    operations = sorted({row["operation"] for row in run_rows})
    if not operations:
        lines.append("No runs recorded yet.")
    for operation in operations:
        lines.append(f"### {operation}")
        lines.append("")
        for arm in ARMS:
            rows = [
                r for r in run_rows if r["operation"] == operation and r["arm"] == arm
            ]
            if not rows:
                lines.append(f"- {arm}: no runs recorded.")
                continue
            # Rows recorded since the route dimension (issue
            # #557) carry a route; older rows carry none and
            # group as the arm unqualified, so a summary over
            # pre-dimension rows renders exactly as it did.
            groups: list[tuple[str | None, list[dict]]] = []
            for row in rows:
                route = row.get("route")
                for key, members in groups:
                    if key == route:
                        members.append(row)
                        break
                else:
                    groups.append((route, [row]))
            for route, members in groups:
                label = arm if route is None else f"{arm} (route: {route})"
                done = [r for r in members if r["completion"] == "complete"]
                totals = [
                    r["total_tokens"]
                    for r in done
                    if r.get("total_tokens") is not None
                ]
                median = _median(totals)
                median_text = (
                    f"median total tokens {median:g} over {len(totals)} completed runs"
                    if median is not None and len(totals) >= 3
                    else f"{len(done)} of {len(members)} runs complete"
                )
                lines.append(
                    f"- {label}: {len(members)} run(s); {median_text}."
                )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cmd_render(args, results: Path) -> int:
    text = render_summary(_load(results / RUNS_FILE), _load(results / COVERAGE_FILE))
    results.mkdir(parents=True, exist_ok=True)
    (results / SUMMARY_FILE).write_text(text, encoding="utf-8")
    print(f"rendered {SUMMARY_FILE} from {_rows_pkg.staterows.provenance()}")
    return 0
