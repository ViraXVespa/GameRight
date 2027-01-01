from __future__ import annotations
from pathlib import Path
from . import rows as _rows_pkg
from .rows import RUNS_FILE, SUMMARY_FILE, _load


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2


def render_summary(rows: list[dict]) -> str:
    lines = [
        "# Flow benchmark summary",
        "",
        "Rendered by `runner/flowrecord.py render` from the "
        "flow rows — their home is the design database's State "
        "schema at the recorders' standing directory, the file "
        "form at a caller-named directory. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the "
        "#110/#188 bar). Medians are over successful runs only, "
        "quoted at n>=3 successful runs; failed runs count in the "
        "cell's success rate. An efficiency figure counts only on "
        "a usable result (design §5).",
        "",
        "Scope: the flow subjects are tiny planted trees "
        "(2–3.5 KB); these figures measure those shapes.",
        "",
        "## Cells",
        "",
        "| Subject | Arm | G scenario | Runs | Complete | Success rate | Median total tokens (successful) |",
        "|---|---|---|---|---|---|---|",
    ]
    cells: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (row["subject"], row["arm"], row.get("g_scenario"))
        cells.setdefault(key, []).append(row)
    for (subject, arm, scenario), members in sorted(
            cells.items(), key=lambda item: (item[0][0], item[0][1])):
        done = [r for r in members if r["completion"] == "complete"]
        totals = [r["total_tokens"] for r in done
                  if r.get("total_tokens") is not None]
        median = _median(totals)
        median_text = (
            f"{median:g} over {len(totals)}"
            if median is not None and len(totals) >= 3
            else "—"
        )
        rate = f"{len(done)}/{len(members)}"
        lines.append(
            f"| {subject} | {arm} | {scenario or '—'} | "
            f"{len(members)} | {len(done)} | {rate} | {median_text} |"
        )
    lines += ["", "## Per-cell detail", ""]
    for (subject, arm, scenario), members in sorted(
            cells.items(), key=lambda item: (item[0][0], item[0][1])):
        lines.append(f"### {subject} — {arm}"
                     + (f" (G: {scenario})" if scenario else ""))
        lines.append("")
        for row in members:
            tokens = (
                f"tokens in {row['input_tokens']} / out "
                f"{row['output_tokens']}"
                if row.get("input_tokens") is not None
                else "tokens unmeasured (see notes)"
            )
            lines.append(
                f"- {row['completion']} — quality "
                f"{row['quality']['verdict']}, usability "
                f"{row['usability']}; {tokens}; steps "
                f"{row.get('steps')}; tool calls "
                f"{row.get('tool_calls')}; reads beyond packet "
                f"{row.get('reads_beyond_packet')}."
            )
        lines.append("")
    lines += ["## Unusable results (design §6)", ""]
    unusable = [r for r in rows if r["usability"] != "usable"]
    if not unusable:
        lines.append("None recorded.")
    for row in unusable:
        lines.append(
            f"- {row['subject']} / {row['task']} — arm {row['arm']}: "
            f"{row['usability']}: {row['unusable_reason']}"
        )
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cmd_render(args, results: Path) -> int:
    text = render_summary(_load(results / RUNS_FILE))
    results.mkdir(parents=True, exist_ok=True)
    (results / SUMMARY_FILE).write_text(text, encoding="utf-8")
    print(f"rendered {SUMMARY_FILE} from {_rows_pkg.staterows.provenance()}")
    return 0
