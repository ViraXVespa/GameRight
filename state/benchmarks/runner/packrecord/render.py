from __future__ import annotations
from pathlib import Path
from . import rows as _rows_pkg
from .rows import ARMS, DRAIN_ARMS, ROWS_FILE, SUMMARY_FILE, _load
from .compare import _arm_figure, _median


def render_summary(rows: list[dict]) -> str:
    lines = [
        "# Skill-pack benchmark summary",
        "",
        "Rendered by `runner/packrecord.py render` from the "
        "pack rows — their home is the design database's State "
        "schema at the recorders' standing directory, the file "
        "form at a caller-named directory. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the "
        "#110/#188 bar). Medians are over completed runs at n>=3; "
        "below that the runs are listed, not summarised. The "
        "conjunction read (pack against the sum of its "
        "singles, per dimension) is `packrecord.py compare` over "
        "these rows.",
        "",
        "Scope: the pack fixtures are synthetic single-purpose "
        "trees built around stated caps, graded from disk "
        "against planted ground truth; these figures measure "
        "performance on trees like the fixtures, not on a real "
        "adopter's repo. Standing annotation: the 2026-12-17 "
        "(0.3.4) pass's lc-3 grades rest on a substituted basis "
        "— see state/benchmarks/README.md, The pack programme.",
        "",
    ]
    runs = [r for r in rows if r.get("kind") == "pack-run"]
    packs = sorted({r["pack"] for r in runs})
    if not packs:
        lines.append("No pack runs recorded yet.")
        lines.append("")
    for pack in packs:
        lines.append(f"## Pack: {pack}")
        lines.append("")
        cells = sorted({
            (r["fixture"], r["configuration"]) for r in runs
            if r["pack"] == pack
        })
        for fixture, configuration in cells:
            lines.append(f"### {fixture} — configuration: {configuration}")
            lines.append("")
            for arm in ARMS:
                members = [None] if arm != "singles" else sorted({
                    r["member"] for r in runs
                    if r["pack"] == pack and r["fixture"] == fixture
                    and r["configuration"] == configuration
                    and r["arm"] == "singles"
                })
                for member in members:
                    cell_rows = [
                        r for r in runs
                        if r["pack"] == pack and r["fixture"] == fixture
                        and r["configuration"] == configuration
                        and r["arm"] == arm
                        and (arm != "singles" or r["member"] == member)
                    ]
                    if not cell_rows:
                        continue
                    label = arm if member is None else f"{arm}: {member}"
                    done = [r for r in cell_rows
                            if r["completion"] == "complete"]
                    fig, n = _arm_figure(cell_rows, "total_tokens")
                    figure = (f"median total tokens {fig:g} over {n} "
                              f"completed runs" if fig is not None
                              else f"{len(done)} of {len(cell_rows)} "
                                   f"runs complete")
                    lines.append(
                        f"- {label}: {len(cell_rows)} run(s); {figure}.")
            lines.append("")
    drains = [r for r in rows if r.get("kind") == "pack-drain"]
    lines.append("## Drain (fixed probe set v1)")
    lines.append("")
    if not drains:
        lines.append("No drain rows recorded yet.")
    for subject in sorted({r["subject"] for r in drains}):
        for arm in DRAIN_ARMS:
            cell_rows = [r for r in drains
                         if r["subject"] == subject and r["arm"] == arm]
            if not cell_rows:
                continue
            totals = [r["total_tokens"] for r in cell_rows
                      if r.get("total_tokens") is not None]
            median = _median(totals) if len(totals) >= 3 else None
            figure = (f"median total tokens {median:g} over "
                      f"{len(totals)} runs" if median is not None
                      else f"{len(cell_rows)} run(s), below n=3")
            bleed = sum(len(r["bleed"]) for r in cell_rows)
            lines.append(f"- {subject} ({arm}): {figure}; "
                         f"bleed incidents {bleed}.")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cmd_render(args, results: Path) -> int:
    text = render_summary(_load(results / ROWS_FILE))
    results.mkdir(parents=True, exist_ok=True)
    (results / SUMMARY_FILE).write_text(text, encoding="utf-8")
    print(f"rendered {SUMMARY_FILE} from {_rows_pkg.staterows.provenance()}")
    return 0
