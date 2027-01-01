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
        "# Prove Full-setup benchmark summary",
        "",
        "Rendered by `runner/proverecord.py render` from the "
        "prove rows — their home is the design database's State "
        "schema at the recorders' standing directory, the file "
        "form at a caller-named directory. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the "
        "#110/#188 bar). Medians are over successful runs only, "
        "quoted at n>=3 successful runs; failed runs count in the "
        "cell's success rate. An efficiency figure counts only on "
        "a usable result. Correctness runs both ways: a stood-up "
        "suite must pass the subject clean and catch the planted "
        "defects (the mutation set stays in scorer custody).",
        "",
        "Scope: the prove subjects are small planted projects "
        "(8–12 KB); these figures measure those shapes.",
        "",
        "## Cells",
        "",
        "| Subject | Arm | Scenario | Runs | Complete | Success rate | Median total tokens (successful) | Mutations caught (all runs) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    cells: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (row["subject"], row["arm"], row["scenario"])
        cells.setdefault(key, []).append(row)
    for (subject, arm, scenario), members in sorted(cells.items()):
        done = [r for r in members if r["completion"] == "complete"]
        totals = [r["total_tokens"] for r in done
                  if r.get("total_tokens") is not None]
        median = _median(totals)
        median_text = (
            f"{median:g} over {len(totals)}"
            if median is not None and len(totals) >= 3
            else "—"
        )
        caught = sum(r["correctness"]["mutations_caught"]
                     for r in members)
        planted = sum(r["correctness"]["mutations_planted"]
                      for r in members)
        lines.append(
            f"| {subject} | {arm} | {scenario} | {len(members)} | "
            f"{len(done)} | {len(done)}/{len(members)} | "
            f"{median_text} | {caught}/{planted} |"
        )
    lines += ["", "## Per-cell detail", ""]
    for (subject, arm, scenario), members in sorted(cells.items()):
        lines.append(f"### {subject} — {arm} ({scenario})")
        lines.append("")
        for row in sorted(members, key=lambda r: r["rep"]):
            cov = row["coverage"]
            cor = row["correctness"]
            tokens = (
                f"tokens in {row['input_tokens']} / out "
                f"{row['output_tokens']}"
                if row.get("input_tokens") is not None
                else "tokens unmeasured (see notes)"
            )
            missed = ", ".join(cor["mutations_missed"]) or "none"
            steps = (f"steps {row['steps']}; "
                     if row.get("steps") is not None else "")
            lines.append(
                f"- rep {row['rep']}: {row['completion']} — "
                f"usability {row['usability']}; coverage zeros "
                f"(uncovered {cov['uncovered_areas']}, unrouted "
                f"{cov['unrouted_cases']}, unproved "
                f"{cov['unproved_cases']}, unreached "
                f"{cov['unreached_shot_states']}) over "
                f"{cov['cases']} cases; clean "
                f"{cor['clean_verdict']}; mutations "
                f"{cor['mutations_caught']}/"
                f"{cor['mutations_planted']} caught (missed: "
                f"{missed}); {tokens}; {steps}"
                f"tool calls {row.get('tool_calls')}."
            )
        lines.append("")
    lines += ["## Unusable results", ""]
    unusable = [r for r in rows if r["usability"] != "usable"]
    if not unusable:
        lines.append("None recorded.")
    for row in unusable:
        lines.append(
            f"- {row['subject']} / {row['task']} — arm "
            f"{row['arm']} ({row['scenario']} rep {row['rep']}): "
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
